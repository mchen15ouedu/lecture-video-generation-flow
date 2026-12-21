"""Scene checks the agent can see: a contact sheet of frames at the moments that matter.

`contact_sheet` grabs a frame just before each Line ends and just after each Mark
(when the picture should show what was just said), labels each with its key, and
tiles them into one PNG. The agent opens the PNG, compares each frame with its
words, and fixes the scene code.

A sheet only samples moments, so it misses what happens between them. `blank_stretches`
scans every frame for the one fault that hides there: an empty screen while the
voice is talking.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from lecture_video.render import ffmpeg


def moments(timing: dict, after_mark: float = 0.6, max_frames: int = 24) -> list[tuple[str, float]]:
    """(label, seconds) for each Mark (+0.6 s) and each Line's end (-0.15 s), in time order."""
    out: list[tuple[str, float]] = []
    for line in timing["lines"]:
        for name, t in line["marks"].items():
            out.append((f"{line['id']}.{name}", min(t + after_mark, line["end"])))
        out.append((f"{line['id']}.end", max(line["start"], line["end"] - 0.15)))
    out.sort(key=lambda x: x[1])
    if len(out) > max_frames:  # keep an even spread
        step = len(out) / max_frames
        out = [out[int(i * step)] for i in range(max_frames)]
    return out


def contact_sheet(video: Path, timing: dict, out: Path, cols: int = 4, thumb_width: int = 480) -> Path:
    from PIL import Image, ImageDraw, ImageFont

    frames_dir = out.parent / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    thumbs: list[tuple[str, Image.Image]] = []
    for i, (label, t) in enumerate(moments(timing)):
        png = frames_dir / f"{i:02d}.png"
        subprocess.run(
            [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(png)],
            capture_output=True,
        )
        if png.exists():
            img = Image.open(png).convert("RGB")
            img.thumbnail((thumb_width, thumb_width * 2))
            thumbs.append((f"{label} @ {t:.1f}s", img))
    if not thumbs:
        raise RuntimeError(f"No frames from {video}")
    tw, th = thumbs[0][1].size
    label_h = 22
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 6, rows * (th + label_h) + (rows + 1) * 6), (40, 40, 40))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for i, (label, img) in enumerate(thumbs):
        r, c = divmod(i, cols)
        x = 6 + c * (tw + 6)
        y = 6 + r * (th + label_h + 6)
        draw.text((x + 2, y + 2), label, fill=(240, 220, 120), font=font)
        sheet.paste(img, (x, y + label_h))
    sheet.save(out)
    return out


def blank_stretches(video: Path, timing: dict, min_talk: float = 1.0, pix_th: float = 0.12, ink: float = 0.0005) -> list[dict]:
    """QA notes (kind `blank`) for each stretch where the picture is empty while the voice speaks.

    Uses ffmpeg's blackdetect: a frame counts as empty when fewer than `ink` (0.05 %) of its
    pixels are brighter than the background, so one small number or title counts as content. A stretch is reported when the voice talks over it for at
    least `min_talk` seconds; the silent lead-in and the closing fade don't count.
    """
    proc = subprocess.run(
        [ffmpeg(), "-hide_banner", "-nostats", "-i", str(video), "-an",
         "-vf", f"scale=640:-2,blackdetect=d=0.5:pic_th={1 - ink}:pix_th={pix_th}", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    notes = []
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+)", proc.stderr):
        a, b = float(m[1]), float(m[2])
        talk = sum(max(0.0, min(b, ln["end"]) - max(a, ln["start"])) for ln in timing["lines"])
        if talk < min_talk:
            continue
        said = " ".join(w[0] for ln in timing["lines"] for w in ln["words"] if a <= w[1] < b)
        notes.append({
            "kind": "blank",
            "what": f"{a:.2f}-{b:.2f}",
            "message": f"empty screen for {b - a:.1f} s while the voice says: {said[:90]}",
            "time": round(a, 2),
        })
    return notes


def words_by_line(timing: dict) -> str:
    """The narration beside each frame label, for reading the sheet against the words."""
    return "\n".join(f"{line['id']} [{line['start']:.1f}-{line['end']:.1f}s] {line['text']}" for line in timing["lines"])


def summary(timing_path: Path) -> dict:
    timing = json.loads(timing_path.read_text(encoding="utf-8"))
    return {"scene": timing["scene"], "seconds": timing["duration"], "wpm": timing["wpm"], "lines": len(timing["lines"])}
