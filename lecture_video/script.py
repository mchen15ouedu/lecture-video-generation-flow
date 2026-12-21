"""The Script: a Lecture's narration, split into Scenes of Lines with sync Marks.

`content/lectures/L###/script.yaml` looks like this:

    lecture: L001
    title: What does 386 really mean?
    credit: Based on "Introductory Algebra" by ... (shown on the end card and in descriptions)
    voice: {voice: am_michael, speed: 1.0}
    fps: 30
    master:
      - id: s01
        title: Only ten symbols          # the chapter title in the description
        refs: [p6, p7]                   # Material pages the scene teaches from
        lines:
          - id: a
            say: Three hundred eighty-six. [[num]] You read that without thinking.
            pause: 0.5                   # silence after the line (default 0.35 s)
    shorts:
      - id: short1
        title: Where is the hundred in 386?
        refs: [p6]
        lines: [...]

A Line's `say` is exactly what the voice speaks. `[[name]]` is a Mark: the moment
the next word starts, which scene code waits for (`self.until("a.num")`). Spoken
text is written out in words ("ten to the power of zero"), never digits or math
symbols, so the voice never guesses how to read them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from lecture_video import paths

MARK = re.compile(r"\[\[([A-Za-z_][A-Za-z0-9_]*)\]\]")
ID = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# Characters the voice would have to guess at: write them out in words instead.
UNSPOKEN = re.compile(r"[0-9=+*/^<>_\\$%&#@{}|~\[\]]")

DEFAULT_PAUSE = 0.35  # silence after a Line
DEFAULT_LEAD = 0.6  # silence before a Scene's first Line, so the picture can settle
DEFAULT_TAIL = 1.0  # silence after a Scene's last Line
WORDS_PER_MINUTE = 150.0  # estimate only; `voice` measures the real pace


@dataclass
class Line:
    id: str
    say: str
    pause: float = DEFAULT_PAUSE

    @property
    def text(self) -> str:
        """What the voice speaks: `say` without its Marks, spaces tidied."""
        return clean(self.say)[0]

    @property
    def marks(self) -> list[tuple[str, int]]:
        """Each Mark's name and the character offset in `text` of the word it precedes."""
        return clean(self.say)[1]

    @property
    def words(self) -> int:
        return len(self.text.split())


@dataclass
class Scene:
    id: str
    kind: str  # "master" or "shorts"
    title: str
    lines: list[Line]
    refs: list[str] = field(default_factory=list)
    summary: str = ""
    lead: float = DEFAULT_LEAD
    tail: float = DEFAULT_TAIL

    @property
    def words(self) -> int:
        return sum(line.words for line in self.lines)

    def estimate(self, wpm: float = WORDS_PER_MINUTE) -> float:
        """Seconds the Scene should run at `wpm`, pauses included."""
        speech = self.words / wpm * 60.0
        pauses = sum(line.pause for line in self.lines[:-1])
        return self.lead + speech + pauses + self.tail


@dataclass
class Script:
    lecture: str
    title: str
    credit: str
    summary: str
    voice: dict
    fps: int
    master: list[Scene]
    shorts: list[Scene]
    path: Path | None = None

    def scenes(self) -> list[Scene]:
        return [*self.master, *self.shorts]

    def scene(self, scene_id: str) -> Scene:
        for scene in self.scenes():
            if scene.id == scene_id:
                return scene
        raise KeyError(f"No scene {scene_id!r} in {self.lecture}'s Script.")


def clean(say: str) -> tuple[str, list[tuple[str, int]]]:
    """Strip Marks from `say`, collapse whitespace, and place each Mark on the next word."""
    out: list[str] = []
    marks: list[tuple[str, int]] = []
    pos = 0
    for match in MARK.finditer(say):
        out.append(say[pos : match.start()])
        text = " ".join("".join(out).split())
        # Offset of the next word: after the text so far plus one space (if any text yet).
        offset = len(text) + (1 if text else 0)
        marks.append((match.group(1), offset))
        pos = match.end()
    out.append(say[pos:])
    text = " ".join("".join(out).split())
    # A Mark after the last word points at the end of the line.
    marks = [(name, min(offset, len(text))) for name, offset in marks]
    return text, marks


def _line(raw: dict, where: str) -> Line:
    if not isinstance(raw, dict) or "id" not in raw or "say" not in raw:
        raise ValueError(f"{where}: every line needs an id and a say.")
    return Line(id=str(raw["id"]), say=str(raw["say"]), pause=float(raw.get("pause", DEFAULT_PAUSE)))


def _scene(raw: dict, kind: str) -> Scene:
    where = f"{kind} scene {raw.get('id', '?')}"
    lines = [_line(item, where) for item in raw.get("lines") or []]
    return Scene(
        id=str(raw["id"]),
        kind=kind,
        title=str(raw.get("title", raw["id"])),
        lines=lines,
        refs=[str(r) for r in raw.get("refs") or []],
        summary=str(raw.get("summary", "")).strip(),
        lead=float(raw.get("lead", DEFAULT_LEAD)),
        tail=float(raw.get("tail", DEFAULT_TAIL)),
    )


def parse(data: dict, path: Path | None = None) -> Script:
    return Script(
        lecture=str(data["lecture"]),
        title=str(data.get("title", "")),
        credit=str(data.get("credit", "")),
        summary=str(data.get("summary", "")).strip(),
        voice=dict(data.get("voice") or {}),
        fps=int(data.get("fps", 30)),
        master=[_scene(raw, "master") for raw in data.get("master") or []],
        shorts=[_scene(raw, "shorts") for raw in data.get("shorts") or []],
        path=path,
    )


def load(lecture: str) -> Script:
    path = paths.script_path(lecture)
    if not path.exists():
        raise SystemExit(f"No Script yet: {path}")
    return parse(yaml.safe_load(path.read_text(encoding="utf-8")), path)


@dataclass
class Issue:
    level: str  # "error" stops voice and render; "warn" is reported
    where: str
    message: str

    def __str__(self) -> str:
        return f"[{self.level}] {self.where}: {self.message}"


SHORT_MAX_SECONDS = 60.0


def check(script: Script, wpm: float = WORDS_PER_MINUTE) -> list[Issue]:
    """Problems that would make the voice misread a line or the render fail."""
    issues: list[Issue] = []
    if not script.master:
        issues.append(Issue("error", "script", "no master scenes"))
    if not script.credit:
        issues.append(Issue("warn", "script", "no credit line for the Material's author"))
    seen: set[str] = set()
    for scene in script.scenes():
        where = f"{scene.kind}/{scene.id}"
        if not ID.match(scene.id):
            issues.append(Issue("error", where, "scene ids are letters, digits and _"))
        if scene.id in seen:
            issues.append(Issue("error", where, "scene id used twice"))
        seen.add(scene.id)
        if not scene.lines:
            issues.append(Issue("error", where, "no lines"))
        if not scene.refs:
            issues.append(Issue("warn", where, "no Material refs: every scene teaches from the Material"))
        line_ids: set[str] = set()
        for line in scene.lines:
            lw = f"{where}.{line.id}"
            if not ID.match(line.id):
                issues.append(Issue("error", lw, "line ids are letters, digits and _"))
            if line.id in line_ids:
                issues.append(Issue("error", lw, "line id used twice in the scene"))
            line_ids.add(line.id)
            if not line.text:
                issues.append(Issue("error", lw, "empty line"))
            bad = sorted(set(UNSPOKEN.findall(line.text)))
            if bad:
                issues.append(Issue("error", lw, f"write {' '.join(bad)} out in words: the voice reads `say` as is"))
            names = [name for name, _ in line.marks]
            for name in {n for n in names if names.count(n) > 1}:
                issues.append(Issue("error", lw, f"mark [[{name}]] used twice"))
            if line.words > 60:
                issues.append(Issue("warn", lw, f"{line.words} words: split long lines so the picture can follow"))
        if scene.kind == "shorts":
            seconds = scene.estimate(wpm)
            if seconds > SHORT_MAX_SECONDS:
                issues.append(Issue("warn", where, f"about {seconds:.0f} s at {wpm:.0f} wpm: a Short should stay under 60 s"))
    return issues
