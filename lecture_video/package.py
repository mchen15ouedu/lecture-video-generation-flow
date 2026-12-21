"""Release copy: one text file per video, its title and its description.

`out/L###/descriptions/<master|short1..>.txt` holds a `TITLE` line and the title
(under 100 characters), a blank line, then a `DESCRIPTION` line and the description.
The Master's description carries chapters (one per Scene, from the rendered
lengths), the credit to the Material's author, and how the video was made (AI
voice, Manim animation). Nothing is published from here.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from lecture_video import paths, render
from lecture_video.script import Script

MADE_WITH = "Narration: AI voice (Kokoro-82M). Animation: Manim Community Edition. No human appears in this video."


def plain(latex: str) -> str:
    """The Script's LaTeX credit as plain text: `\\emph{X}` -> X, line breaks -> ", "."""
    text = re.sub(r"\\(?:emph|textit|textbf)\{([^{}]*)\}", r"\1", latex)
    text = re.sub(r"\s*\\\\\s*", ", ", text)
    text = re.sub(r"\\[A-Za-z]+\s*", "", text).replace("{", "").replace("}", "")
    return " ".join(text.split())


def _stamp(t: float) -> str:
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


def chapters(script: Script) -> list[tuple[float, str]]:
    """(start, title) per Master Scene, from the rendered Scenes' lengths."""
    out, t = [], 0.0
    for scene in script.master:
        out.append((t, scene.title))
        muxed = render.scene_dir(script.lecture, scene, "final") / f"{scene.id}.mp4"
        if muxed.exists():
            t += render.duration(muxed)
        else:
            t += json.loads(paths.timing_path(script.lecture, scene.id).read_text(encoding="utf-8"))["duration"]
    return out


def file_text(title: str, description: str) -> str:
    if len(title) >= 100:
        raise ValueError(f"Title must be under 100 characters: {title!r}")
    return f"TITLE\n{title}\n\nDESCRIPTION\n{description.strip()}\n"


def write(script: Script, master_url: str | None = None) -> list[Path]:
    folder = paths.out_dir(script.lecture) / "descriptions"
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    chap = "\n".join(f"{_stamp(t)} {title}" for t, title in chapters(script))
    master = "\n\n".join(
        part
        for part in [
            script.summary,
            "Chapters\n" + chap,
            f"Based on {plain(script.credit)}" if script.credit else "",
            MADE_WITH,
        ]
        if part
    )
    path = folder / "master.txt"
    path.write_text(file_text(script.title, master), encoding="utf-8")
    written.append(path)
    link = f"Full lesson: {script.title} ▶ {master_url}" if master_url else f"Full lesson: {script.title} (link the Master once it is up)"
    for scene in script.shorts:
        body = "\n\n".join(
            part
            for part in [scene.summary, link, f"Based on {plain(script.credit)}" if script.credit else "", MADE_WITH, "#math #algebra #shorts"]
            if part
        )
        path = folder / f"{scene.id}.txt"
        path.write_text(file_text(scene.title, body), encoding="utf-8")
        written.append(path)
    return written
