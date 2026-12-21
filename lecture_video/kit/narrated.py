"""`NarratedScene`: the base class every Lecture scene extends.

The narration is voiced first (`voice` stage), so every Line, Mark and word already
has a time. A scene never guesses durations: it waits on the voice.

    class S02(NarratedScene):
        def construct(self):
            n = MathTex("386").scale(2)
            self.until("a")                        # wait for line a to start
            self.play_until("a.show", Write(n))    # animate, finishing as [[show]] is spoken
            self.until("b.three")                  # hold until the word after [[three]]
            self.play(Indicate(n[0][0]), run_time=self.span("b.three", "b.end"))
            self.finish()                          # hold to the end of the narration, fade out

The clock is the number of frames written so far, so waits never drift. When the
picture runs late (an animation outlasts its words), the lateness is logged, and
the layout check logs text that leaves the frame or overlaps other text. Both
land in the scene's QA file, which `scenes check` reports.
"""

from __future__ import annotations

import inspect
import json
import os
from pathlib import Path

from manim import (
    DOWN,
    UP,
    FadeOut,
    Integer,
    DecimalNumber,
    MarkupText,
    MathTex,
    Mobject,
    Paragraph,
    Scene,
    SingleStringMathTex,
    Tex,
    Text,
    config,
)

from lecture_video.kit.style import BG

ASPECT = os.environ.get("LV_ASPECT", "16:9")
PORTRAIT = ASPECT == "9:16"
MARGIN = 0.35
CAPTION_BAND = 0.20  # bottom fifth of a Short is kept for burned-in captions

if PORTRAIT:
    config.frame_width = 8.0
    config.frame_height = 8.0 * 16 / 9
else:
    config.frame_height = 8.0
    config.frame_width = 8.0 * 16 / 9
config.background_color = BG

TEXT_TYPES = (Text, MarkupText, Paragraph, Tex, MathTex, SingleStringMathTex, Integer, DecimalNumber)


class Timeline:
    """Times from a scene's Timing, by key: `a` (line a starts), `a.end`, `a.<mark>`, `end`."""

    def __init__(self, data: dict):
        self.data = data
        self.duration = float(data["duration"])
        self.keys: dict[str, float] = {"end": self.duration, "start": 0.0}
        for line in data["lines"]:
            lid = line["id"]
            self.keys[lid] = line["start"]
            self.keys[f"{lid}.start"] = line["start"]
            self.keys[f"{lid}.end"] = line["end"]
            for name, t in line["marks"].items():
                self.keys[f"{lid}.{name}"] = t

    def __call__(self, key: str | float) -> float:
        if isinstance(key, (int, float)):
            return float(key)
        if key not in self.keys:
            known = ", ".join(k for k in self.keys if "." in k)
            raise KeyError(f"No {key!r} in scene {self.data['scene']}'s Timing. Marks: {known}")
        return self.keys[key]

    def words(self, line_id: str) -> list[tuple[str, float, float]]:
        for line in self.data["lines"]:
            if line["id"] == line_id:
                return [tuple(w) for w in line["words"]]
        raise KeyError(line_id)


def _timing_for(cls: type) -> tuple[dict, Path | None]:
    """The Timing named by LV_TIMING, or the one beside the scene file's Lecture."""
    env = os.environ.get("LV_TIMING")
    if env:
        return json.loads(Path(env).read_text(encoding="utf-8")), Path(env)
    from lecture_video import paths

    file = Path(inspect.getfile(cls)).resolve()
    # content/lectures/L###/scenes/<kind>/<scene>.py
    lecture = file.parents[2].name
    path = paths.timing_path(lecture, file.stem)
    if not path.exists():
        raise SystemExit(f"No Timing at {path}: run `python -m lecture_video voice {lecture}` first.")
    return json.loads(path.read_text(encoding="utf-8")), path


def _visible(m: Mobject) -> bool:
    for sm in m.family_members_with_points():
        try:
            if max(sm.get_fill_opacity(), sm.get_stroke_opacity()) > 0.05:
                return True
        except Exception:
            return True
    return False


def _label(m: Mobject) -> str:
    for attr in ("tex_string", "text", "original_text"):
        value = getattr(m, attr, None)
        if isinstance(value, str) and value.strip():
            return value.strip()[:40]
    if isinstance(m, (Integer, DecimalNumber)):
        return str(m.get_value())
    return type(m).__name__


class NarratedScene(Scene):
    """A scene timed by its narration. See the module docstring."""

    def setup(self):
        data, path = _timing_for(type(self))
        self.tl = Timeline(data)
        self.portrait = PORTRAIT
        self.W = config.frame_width
        self.H = config.frame_height
        bottom = -self.H / 2 + (CAPTION_BAND * self.H if PORTRAIT else 0.0) + MARGIN
        self.safe = {
            "left": -self.W / 2 + MARGIN,
            "right": self.W / 2 - MARGIN,
            "top": self.H / 2 - MARGIN,
            "bottom": bottom,
        }
        self._qa: list[dict] = []
        self._qa_seen: set[str] = set()
        self._qa_path = Path(os.environ["LV_QA"]) if os.environ.get("LV_QA") else None

    # ---- clock -----------------------------------------------------------------------
    @property
    def now(self) -> float:
        return float(self.renderer.time)

    def t(self, key: str | float) -> float:
        """Seconds from the scene's start of a Timing key."""
        return self.tl(key)

    def word(self, line: str, w: str, nth: int = 1) -> float:
        """Start time of the nth spoken `w` in a line: for beats that have no Mark.

        Pass the result to until/left like any key: `self.until(self.word("e", "ten"), -0.1)`.
        """
        hits = [s for (x, s, _e) in self.tl.words(line) if x.lower().strip(".,?!:;'\"") == w.lower()]
        if len(hits) < nth:
            raise KeyError(f"{w!r} is spoken {len(hits)} time(s) in line {line!r}, not {nth}")
        return hits[nth - 1]

    def until(self, key: str | float, offset: float = 0.0) -> None:
        """Hold the picture until `key` (+ `offset` seconds)."""
        target = self.t(key) + offset
        dt = target - self.now
        if dt >= 1.0 / config.frame_rate:
            self.wait(dt)
        elif dt < -0.25:
            self._log("late", f"{key}{offset:+.2f}" if offset else str(key), f"picture is {-dt:.2f} s behind the voice")

    def left(self, key: str | float, min_time: float = 0.3) -> float:
        """Seconds from now until `key`, at least `min_time`: a run_time that lands on the word."""
        return max(min_time, self.t(key) - self.now)

    def play_until(self, key: str | float, *animations, min_time: float = 0.3, **kwargs) -> None:
        """Play `animations` so they finish as `key` is spoken."""
        self.play(*animations, run_time=self.left(key, min_time), **kwargs)

    def span(self, a: str | float, b: str | float, min_time: float = 0.2) -> float:
        """Seconds between two Timing keys."""
        return max(min_time, self.t(b) - self.t(a))

    def finish(self, fade: bool = True, fade_time: float = 0.5) -> None:
        """Hold to the end of the narration; fade everything out as it ends."""
        if fade and self.mobjects:
            self.until("end", -fade_time)
            self.play(FadeOut(*self.mobjects), run_time=fade_time)
        self.until("end")

    # ---- layout -------------------------------------------------------------------------
    def in_safe(self, mob: Mobject, buff: float = 0.0, scale_down: bool = True) -> Mobject:
        """Scale `mob` down (never up) to fit the safe area, and move it inside it."""
        s = self.safe
        width = s["right"] - s["left"] - 2 * buff
        height = s["top"] - s["bottom"] - 2 * buff
        if scale_down and (mob.width > width or mob.height > height):
            mob.scale(min(width / max(mob.width, 1e-6), height / max(mob.height, 1e-6)))
        dx = max(0, s["left"] + buff - mob.get_left()[0]) - max(0, mob.get_right()[0] - (s["right"] - buff))
        dy = max(0, s["bottom"] + buff - mob.get_bottom()[1]) - max(0, mob.get_top()[1] - (s["top"] - buff))
        mob.shift([dx, dy, 0])
        return mob

    @property
    def safe_center(self):
        s = self.safe
        return [(s["left"] + s["right"]) / 2, (s["top"] + s["bottom"]) / 2, 0]

    def top_edge(self, buff: float = 0.0) -> float:
        return self.safe["top"] - buff

    # ---- QA -----------------------------------------------------------------------------
    def play(self, *args, **kwargs):
        super().play(*args, **kwargs)
        self._check_layout()

    def _texts(self) -> list[Mobject]:
        found: list[Mobject] = []

        def walk(m: Mobject):
            if isinstance(m, TEXT_TYPES):
                found.append(m)
                return
            for sub in m.submobjects:
                walk(sub)

        for m in self.mobjects:
            walk(m)
        return [m for m in found if _visible(m)]

    def _check_layout(self) -> None:
        texts = self._texts()
        w, h = self.W / 2, self.H / 2
        band = -h + CAPTION_BAND * self.H if self.portrait else None
        for m in texts:
            left, right = m.get_left()[0], m.get_right()[0]
            bottom, top = m.get_bottom()[1], m.get_top()[1]
            if left < -w + 0.05 or right > w - 0.05 or bottom < -h + 0.05 or top > h - 0.05:
                self._log("off_frame", _label(m), f"text runs past the frame edge (x {left:.2f}..{right:.2f}, y {bottom:.2f}..{top:.2f})")
            elif band is not None and bottom < band:
                self._log("caption_band", _label(m), f"text enters the caption band (bottom {bottom:.2f} < {band:.2f})")
        for i, a in enumerate(texts):
            for b in texts[i + 1 :]:
                if a in b.get_family() or b in a.get_family():
                    continue
                ox = min(a.get_right()[0], b.get_right()[0]) - max(a.get_left()[0], b.get_left()[0])
                oy = min(a.get_top()[1], b.get_top()[1]) - max(a.get_bottom()[1], b.get_bottom()[1])
                if ox <= 0 or oy <= 0:
                    continue
                smaller = min(a.width * a.height, b.width * b.height)
                if smaller > 0 and ox * oy > 0.25 * smaller:
                    self._log("overlap", f"{_label(a)} | {_label(b)}", "two texts overlap")

    def _log(self, kind: str, what: str, message: str) -> None:
        key = f"{kind}|{what}"
        if key in self._qa_seen:
            return
        self._qa_seen.add(key)
        self._qa.append({"kind": kind, "what": what, "message": message, "time": round(self.now, 2)})

    def tear_down(self):
        super().tear_down()
        if self._qa_path is not None:
            self._qa_path.parent.mkdir(parents=True, exist_ok=True)
            self._qa_path.write_text(json.dumps(self._qa, indent=1), encoding="utf-8")
