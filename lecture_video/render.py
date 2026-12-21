"""Render: Manim draws each Scene, ffmpeg lays its narration under it and joins the Scenes.

- `render_scene` runs Manim on one scene file with its Timing (16:9 for the Master,
  9:16 for a Short; a Short is drawn natively for the phone, never cropped).
- `mux` puts the Scene's narration under its picture. A picture that ran long is
  matched with silence, so no later Scene drifts.
- `master` joins the Master's Scenes; `short` adds burned-in captions. Both are
  levelled to -16 LUFS (two-pass loudnorm, -1.5 dBTP).

Quality "preview" (480p, 15 fps) is for checking scenes; "final" is 1080p at the
Script's fps.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lecture_video import captions, paths
from lecture_video.script import Scene, Script

QUALITY = {
    "preview": {"landscape": (854, 480), "portrait": (480, 854), "fps": 15},
    "final": {"landscape": (1920, 1080), "portrait": (1080, 1920), "fps": None},  # fps from the Script
}
LUFS = "I=-16:TP=-1.5:LRA=11"


def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise SystemExit("ffmpeg not found on PATH (winget install Gyan.FFmpeg).")
    return exe


def _run(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")


def scene_class(file: Path) -> str:
    """The one NarratedScene subclass a scene file defines."""
    names = re.findall(r"^class\s+(\w+)\s*\(\s*NarratedScene\s*\)", file.read_text(encoding="utf-8"), re.M)
    if len(names) != 1:
        raise SystemExit(f"{file} must define exactly one `class X(NarratedScene)`; found {names or 'none'}.")
    return names[0]


def scene_dir(lecture: str, scene: Scene, quality: str) -> Path:
    return paths.work_dir(lecture) / "render" / quality / scene.id


def render_scene(script: Script, scene: Scene, quality: str = "final") -> dict:
    """Draw one Scene with Manim; return where its silent video and QA log are."""
    file = paths.scene_file(script.lecture, scene.kind, scene.id)
    if not file.exists():
        raise SystemExit(f"No scene code for {scene.id}: {file}")
    timing = paths.timing_path(script.lecture, scene.id)
    if not timing.exists():
        raise SystemExit(f"No Timing for {scene.id}: run `voice {script.lecture}` first.")
    q = QUALITY[quality]
    portrait = scene.kind == "shorts"
    width, height = q["portrait" if portrait else "landscape"]
    fps = q["fps"] or script.fps
    out = scene_dir(script.lecture, scene, quality)
    out.mkdir(parents=True, exist_ok=True)
    qa_file = out / "qa.json"
    log_file = out / "manim.log"
    env = dict(os.environ)
    env.update(
        {
            "LV_TIMING": str(timing),
            "LV_ASPECT": "9:16" if portrait else "16:9",
            "LV_QA": str(qa_file),
            "PYTHONPATH": str(paths.REPO) + os.pathsep + env.get("PYTHONPATH", ""),
            "PYTHONIOENCODING": "utf-8",
        }
    )
    cls = scene_class(file)
    cmd = [
        sys.executable, "-m", "manim", "render", str(file), cls,
        "--resolution", f"{width},{height}",
        "--frame_rate", str(fps),
        "--media_dir", str(out / "media"),
        "--output_file", scene.id,
        "--disable_caching",
        "--progress_bar", "none",
        "--format", "mp4",
    ]
    proc = _run(cmd, cwd=paths.REPO, env=env)
    log_file.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    videos = sorted((out / "media" / "videos").rglob(f"{scene.id}.mp4"), key=lambda p: p.stat().st_mtime)
    if proc.returncode != 0 or not videos:
        tail = "\n".join((proc.stderr or proc.stdout).strip().splitlines()[-25:])
        return {"scene": scene.id, "ok": False, "log": str(log_file), "error": tail}
    video = out / f"{scene.id}.silent.mp4"
    shutil.copyfile(videos[-1], video)
    qa = json.loads(qa_file.read_text(encoding="utf-8")) if qa_file.exists() else []
    from lecture_video.qa import blank_stretches  # qa imports render, so import here

    qa += blank_stretches(video, json.loads(timing.read_text(encoding="utf-8")))
    return {"scene": scene.id, "ok": True, "video": str(video), "qa": qa, "log": str(log_file)}


def duration(file: Path) -> float:
    proc = _run([ffmpeg(), "-hide_banner", "-i", str(file)])
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", proc.stderr)
    if not m:
        raise RuntimeError(f"Can't read the length of {file}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def mux(video: Path, audio: Path, out: Path, fps: int) -> Path:
    """Narration under the picture; the longer of the two sets the length."""
    length = max(duration(video), duration(audio))
    cmd = [
        ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(video), "-i", str(audio),
        "-filter_complex", f"[0:v]tpad=stop_mode=clone:stop_duration=30,fps={fps},format=yuv420p[v];[1:a]aresample=48000,apad[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{length:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(fps),
        "-c:a", "aac", "-b:a", "192k", "-ac", "2",
        str(out),
    ]
    proc = _run(cmd)
    if proc.returncode != 0:
        raise RuntimeError(f"mux failed for {video.name}: {proc.stderr[-800:]}")
    return out


def _loudnorm(src: Path, dst: Path, extra_vf: str | None = None, cwd: Path | None = None) -> Path:
    """Two-pass loudnorm of the audio; the picture is copied, or re-encoded if `extra_vf` draws on it."""
    probe = _run([ffmpeg(), "-hide_banner", "-i", str(src), "-af", f"loudnorm={LUFS}:print_format=json", "-f", "null", "-"])
    found = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", probe.stderr, re.S)
    af = f"loudnorm={LUFS}"
    if found:
        m = json.loads(found[-1])
        af = (
            f"loudnorm={LUFS}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
            f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
        )
    video = ["-vf", extra_vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18"] if extra_vf else ["-c:v", "copy"]
    cmd = [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-af", af, "-ar", "48000", *video,
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)]
    proc = _run(cmd, cwd=cwd)
    if proc.returncode != 0:
        raise RuntimeError(f"loudnorm failed: {proc.stderr[-800:]}")
    return dst


def render_many(script: Script, scenes: list[Scene], quality: str, jobs: int) -> list[dict]:
    """Draw several Scenes at once (each Manim process needs about 1 GB)."""
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        return list(pool.map(lambda s: render_scene(script, s, quality), scenes))


def muxed_scene(script: Script, scene: Scene, quality: str) -> Path:
    silent = scene_dir(script.lecture, scene, quality) / f"{scene.id}.silent.mp4"
    out = scene_dir(script.lecture, scene, quality) / f"{scene.id}.mp4"
    fps = QUALITY[quality]["fps"] or script.fps
    return mux(silent, paths.scene_audio(script.lecture, scene.id), out, fps)


def master(script: Script, quality: str = "final") -> Path:
    """Join the Master's Scenes into one video with level narration."""
    parts = [muxed_scene(script, scene, quality) for scene in script.master]
    work = paths.work_dir(script.lecture) / "render" / quality
    listing = work / "master.concat.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    joined = work / "master.joined.mp4"
    proc = _run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(joined)])
    if proc.returncode != 0:
        raise RuntimeError(f"concat failed: {proc.stderr[-800:]}")
    out = paths.out_dir(script.lecture)
    out.mkdir(parents=True, exist_ok=True)
    name = "master.mp4" if quality == "final" else "master.preview.mp4"
    final = _loudnorm(joined, out / name)
    captions.write_srt(script, out / "master.srt")
    return final


def short(script: Script, scene: Scene, quality: str = "final") -> Path:
    """One Short: its Scene with narration and burned-in captions."""
    muxed = muxed_scene(script, scene, quality)
    work = muxed.parent
    ass = work / "captions.ass"
    width, height = QUALITY[quality]["portrait"]
    captions.write_ass(script, scene, ass, width, height)
    out = paths.out_dir(script.lecture) / "shorts"
    out.mkdir(parents=True, exist_ok=True)
    name = f"{scene.id}.mp4" if quality == "final" else f"{scene.id}.preview.mp4"
    # Run ffmpeg inside the work folder so the subtitles path needs no Windows escaping.
    return _loudnorm(muxed, out / name, extra_vf="ass=captions.ass", cwd=work)
