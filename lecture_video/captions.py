"""Captions from the voice's word timings: an SRT beside the Master, burned-in ASS on Shorts.

Captions show the Script's own words (with its punctuation), timed by the words the
voice reported, in short chunks that break at sentence ends and, when long, commas.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from lecture_video import paths
from lecture_video.script import Scene, Script


def _spans(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(), m.start(), m.end()) for m in re.finditer(r"\S+", text)]


def timed_words(line: dict) -> list[tuple[str, float, float]]:
    """Each written word of a Timing line with its start and end, from the voiced words."""
    from lecture_video.voice import Word, word_offsets

    text = line["text"]
    voiced = [Word(*w) for w in line["words"]]
    offsets = word_offsets(text, voiced)
    out: list[tuple[str, float | None, float | None]] = []
    for word, a, b in _spans(text):
        hits = [w for w, off in zip(voiced, offsets) if a <= off < b]
        out.append((word, hits[0].start if hits else None, hits[-1].end if hits else None))
    # Fill gaps by interpolating between known neighbours (or the line's edges).
    start, end = line["start"], line["end"]
    filled: list[tuple[str, float, float]] = []
    for i, (word, s, e) in enumerate(out):
        if s is None:
            prev = next((filled[j][2] for j in range(len(filled) - 1, -1, -1)), start)
            nxt = next((out[j][1] for j in range(i + 1, len(out)) if out[j][1] is not None), end)
            s, e = prev, max(prev, min(nxt, prev + 0.3))
        filled.append((word, s, e))
    return filled


def chunks(words: list[tuple[str, float, float]], limit: int) -> list[tuple[str, float, float]]:
    """Group words into captions of at most `limit` characters, breaking at sentence ends."""
    out: list[tuple[str, float, float]] = []
    cur: list[tuple[str, float, float]] = []

    def flush():
        if cur:
            out.append((" ".join(w for w, _, _ in cur), cur[0][1], cur[-1][2]))
            cur.clear()

    for word in words:
        over = cur and len(" ".join(w for w, _, _ in cur)) + 1 + len(word[0]) > limit
        # Let a sentence's last word run a little over rather than sit alone on the next caption.
        ends = re.search(r"[.?!:;]$", word[0]) and len(" ".join(w for w, _, _ in cur)) + 1 + len(word[0]) <= limit + 12
        if over and not ends:
            flush()
        cur.append(word)
        length = len(" ".join(w for w, _, _ in cur))
        if re.search(r"[.?!:;]$", word[0]) or (word[0].endswith(",") and length > limit * 0.6):
            flush()
    flush()
    return out


def _scene_captions(lecture: str, scene: Scene, limit: int) -> list[tuple[str, float, float]]:
    timing = json.loads(paths.timing_path(lecture, scene.id).read_text(encoding="utf-8"))
    caps: list[tuple[str, float, float]] = []
    for line in timing["lines"]:
        caps.extend(chunks(timed_words(line), limit))
    return caps


def _srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(script: Script, out: Path, limit: int = 42) -> Path:
    """The Master's captions, each Scene offset by the length of the Scenes before it."""
    lines: list[str] = []
    offset = 0.0
    n = 0
    for scene in script.master:
        timing = json.loads(paths.timing_path(script.lecture, scene.id).read_text(encoding="utf-8"))
        for text, s, e in _scene_captions(script.lecture, scene, limit):
            n += 1
            lines += [str(n), f"{_srt_time(offset + s)} --> {_srt_time(offset + max(e, s + 0.4))}", text, ""]
        offset += _scene_length(script, scene, timing)
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def _scene_length(script: Script, scene: Scene, timing: dict) -> float:
    """The muxed Scene's length: the longer of picture and narration."""
    from lecture_video import render

    muxed = render.scene_dir(script.lecture, scene, "final") / f"{scene.id}.mp4"
    if muxed.exists():
        try:
            return render.duration(muxed)
        except Exception:
            pass
    return float(timing["duration"])


def _ass_time(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass(script: Script, scene: Scene, out: Path, width: int, height: int, limit: int = 30) -> Path:
    """Burned-in captions for a Short, set in the caption band at the bottom of the frame."""
    size = round(height * 0.034)
    margin_v = round(height * 0.075)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Segoe UI Semibold,{size},&H00ECECEC,&H00ECECEC,&H00141110,&H96141110,0,0,0,0,100,100,0,0,1,{max(2, size // 14)},0,2,{round(width * 0.08)},{round(width * 0.08)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for text, s, e in _scene_captions(script.lecture, scene, limit):
        safe = text.replace("{", "(").replace("}", ")")
        events.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(max(e, s + 0.4))},Cap,,0,0,0,,{safe}")
    out.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out
