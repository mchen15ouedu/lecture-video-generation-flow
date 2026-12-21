"""`python -m lecture_video <command>`: the fixed steps of the lecture-video workflow.

    ingest <pdf> L001 --pages 6-11     Material pages as text + pictures for the agent
    outline <pdf>                      the PDF's chapters and their pages
    check L001                         check the Script (spoken text, ids, Marks, lengths)
    voice L001 [--only s01 short1]     voice every Line; write each Scene's audio + Timing
    voices                             audition clip of the available voices
    scenes L001 [ids] [--jobs 4]       preview-render scenes, QA log + contact sheet each
    render L001 master|shorts|all      final render (1080p) of the Master and/or Shorts
    package L001 [--master-url URL]    title + description file per video
    status L001                        what exists for the Lecture

The creative steps (Lesson Plan, Script, scene code) are the agent's: see the
skills in .claude/skills/.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _print(obj) -> None:
    print(json.dumps(obj, indent=1, ensure_ascii=False, default=str))


def cmd_ingest(a) -> int:
    from lecture_video import ingest

    m = ingest.ingest(Path(a.pdf), a.lecture, a.pages, a.title)
    from lecture_video import paths

    _print({"material": str(paths.work_dir(a.lecture) / "material"), "pages": [p["ref"] for p in m["pages"]], "title": m["title"]})
    return 0


def cmd_outline(a) -> int:
    from lecture_video import ingest

    for item in ingest.outline(Path(a.pdf)):
        print(f"{'  ' * (item['level'] - 1)}{item['title']}  (p{item['page']})")
    return 0


def cmd_check(a) -> int:
    from lecture_video import script

    s = script.load(a.lecture)
    issues = script.check(s)
    for issue in issues:
        print(issue)
    est = {sc.id: round(sc.estimate(), 1) for sc in s.scenes()}
    master = sum(est[sc.id] for sc in s.master)
    _print({"master_seconds_estimate": round(master, 1), "scenes": est, "errors": sum(i.level == "error" for i in issues)})
    return 1 if any(i.level == "error" for i in issues) else 0


def cmd_voice(a) -> int:
    from lecture_video import script, voice

    s = script.load(a.lecture)
    errors = [i for i in script.check(s) if i.level == "error"]
    if errors:
        for e in errors:
            print(e)
        return 1
    timings = voice.build(s, a.only)
    rows = [{"scene": t["scene"], "seconds": t["duration"], "wpm": t["wpm"]} for t in timings]
    master = sum(t["duration"] for t in timings if t["kind"] == "master")
    _print({"scenes": rows, "master_seconds": round(master, 1)})
    return 0


SAMPLE = "Here is a number you have read a thousand times. Three hundred eighty-six. But where, exactly, is the hundred?"


def cmd_voices(a) -> int:
    import numpy as np
    import soundfile as sf

    from lecture_video import paths, voice

    out = paths.DATA / "voice-audition"
    out.mkdir(parents=True, exist_ok=True)
    parts = []
    for name in a.names:
        audio, _ = voice.synthesize(SAMPLE, name, a.speed)
        sf.write(out / f"{name}.wav", audio, voice.SR)
        parts += [audio, np.zeros(int(0.8 * voice.SR), dtype=np.float32)]
        print(f"{name}: {len(audio) / voice.SR:.1f} s")
    sf.write(out / "all.wav", np.concatenate(parts), voice.SR)
    print(out / "all.wav")
    return 0


def cmd_scenes(a) -> int:
    from lecture_video import paths, qa, render, script

    s = script.load(a.lecture)
    scenes = [sc for sc in s.scenes() if not a.ids or sc.id in a.ids]
    results = render.render_many(s, scenes, "preview", a.jobs)
    report = []
    for sc, res in zip(scenes, results):
        row = {"scene": sc.id, "ok": res["ok"]}
        if res["ok"]:
            timing = json.loads(paths.timing_path(s.lecture, sc.id).read_text(encoding="utf-8"))
            muxed = render.muxed_scene(s, sc, "preview")
            sheet = qa.contact_sheet(muxed, timing, render.scene_dir(s.lecture, sc, "preview") / "sheet.png")
            row.update({"video": str(muxed), "sheet": str(sheet), "qa": res["qa"], "picture_seconds": round(render.duration(Path(res["video"])), 2), "voice_seconds": timing["duration"]})
        else:
            row.update({"error": res["error"], "log": res["log"]})
        report.append(row)
    _print(report)
    return 0 if all(r["ok"] for r in report) else 1


def cmd_render(a) -> int:
    from lecture_video import render, script

    s = script.load(a.lecture)
    todo = []
    if a.what in ("master", "all"):
        todo += [sc for sc in s.master if not a.only or sc.id in a.only]
    if a.what in ("shorts", "all"):
        todo += [sc for sc in s.shorts if not a.only or sc.id in a.only]
    results = render.render_many(s, todo, a.quality, a.jobs)
    failed = [r for r in results if not r["ok"]]
    for r in failed:
        print(f"FAILED {r['scene']}: {r['error']}\n  log: {r['log']}")
    if failed:
        return 1
    out = {"qa": {r["scene"]: r["qa"] for r in results if r["qa"]}}
    if a.what in ("master", "all") and not a.only:
        master = render.master(s, a.quality)
        out["master"] = {"file": str(master), "seconds": round(render.duration(master), 1)}
    if a.what in ("shorts", "all"):
        out["shorts"] = []
        for sc in s.shorts:
            if a.only and sc.id not in a.only:
                continue
            f = render.short(s, sc, a.quality)
            out["shorts"].append({"file": str(f), "seconds": round(render.duration(f), 1)})
    _print(out)
    return 0


def cmd_package(a) -> int:
    from lecture_video import package, script

    s = script.load(a.lecture)
    for p in package.write(s, a.master_url):
        print(p)
    return 0


def cmd_status(a) -> int:
    from lecture_video import paths, script

    content, work, out = paths.content_dir(a.lecture), paths.work_dir(a.lecture), paths.out_dir(a.lecture)
    info = {
        "material_pages": sorted(p.stem for p in (work / "material").glob("p*.txt")),
        "lesson_plan": (content / "lesson-plan.md").exists(),
        "script": paths.script_path(a.lecture).exists(),
    }
    if info["script"]:
        s = script.load(a.lecture)
        info["scenes"] = {
            sc.id: {
                "voiced": paths.timing_path(a.lecture, sc.id).exists(),
                "code": paths.scene_file(a.lecture, sc.kind, sc.id).exists(),
            }
            for sc in s.scenes()
        }
    info["outputs"] = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()) if out.exists() else []
    _print(info)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="lecture_video", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    x = sub.add_parser("ingest")
    x.add_argument("pdf")
    x.add_argument("lecture")
    x.add_argument("--pages")
    x.add_argument("--title")
    x.set_defaults(fn=cmd_ingest)

    x = sub.add_parser("outline")
    x.add_argument("pdf")
    x.set_defaults(fn=cmd_outline)

    x = sub.add_parser("check")
    x.add_argument("lecture")
    x.set_defaults(fn=cmd_check)

    x = sub.add_parser("voice")
    x.add_argument("lecture")
    x.add_argument("--only", nargs="*")
    x.set_defaults(fn=cmd_voice)

    x = sub.add_parser("voices")
    x.add_argument("names", nargs="*", default=["am_michael", "am_fenrir", "am_puck", "bm_george", "af_heart"])
    x.add_argument("--speed", type=float, default=1.0)
    x.set_defaults(fn=cmd_voices)

    x = sub.add_parser("scenes")
    x.add_argument("lecture")
    x.add_argument("ids", nargs="*")
    x.add_argument("--jobs", type=int, default=3)
    x.set_defaults(fn=cmd_scenes)

    x = sub.add_parser("render")
    x.add_argument("lecture")
    x.add_argument("what", choices=["master", "shorts", "all"])
    x.add_argument("--only", nargs="*")
    x.add_argument("--quality", choices=["final", "preview"], default="final")
    x.add_argument("--jobs", type=int, default=3)
    x.set_defaults(fn=cmd_render)

    x = sub.add_parser("package")
    x.add_argument("lecture")
    x.add_argument("--master-url")
    x.set_defaults(fn=cmd_package)

    x = sub.add_parser("status")
    x.add_argument("lecture")
    x.set_defaults(fn=cmd_status)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
