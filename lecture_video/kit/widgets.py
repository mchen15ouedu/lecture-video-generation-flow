"""Reusable pictures for number lessons: colored numerals, place charts, base-ten blocks.

Every widget is an ordinary Manim VGroup, so it animates like any other mobject.
"""

from __future__ import annotations

from fractions import Fraction

from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Brace,
    Line,
    MathTex,
    Square,
    Tex,
    VGroup,
)

from lecture_video.kit.style import DIM, INK, PLACE_COLORS, PLACE_NAMES, place_color


def text(s: str, size: float = 40, color: str = INK) -> Tex:
    """A line of prose in the LaTeX face."""
    return Tex(s, font_size=size, color=color)


def math(s: str, size: float = 48, color: str = INK) -> MathTex:
    return MathTex(s, font_size=size, color=color)


def _exps(numeral: str) -> list[int | None]:
    """The exponent of each character's place; None for the decimal point."""
    whole, _, frac = numeral.partition(".")
    exps: list[int | None] = list(range(len(whole) - 1, -1, -1))
    if "." in numeral:
        exps.append(None)
        exps.extend(range(-1, -len(frac) - 1, -1))
    return exps


class PlaceNumber(VGroup):
    """A numeral built one digit at a time, each digit colored by its place.

    `PlaceNumber("386.25")` gives `.digits[2]` (the 3), `.digits[-2]` (the 5) and
    `.point`. Pass `base=2, subscript=True` to write 10001 with a small 2.
    `colored=False` draws every digit in ink (color them later, place by place).
    """

    def __init__(
        self,
        numeral: str,
        base: int = 10,
        font_size: float = 96,
        colored: bool = True,
        subscript: bool = False,
        buff: float = 0.06,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.numeral = numeral
        self.base = base
        self.digits: dict[int, MathTex] = {}
        self.point: MathTex | None = None
        chars = [c for c in numeral]
        for char, exp in zip(chars, _exps(numeral)):
            if exp is None:
                mob = MathTex(".", font_size=font_size, color=INK)
                self.point = mob
            else:
                mob = MathTex(char, font_size=font_size, color=place_color(exp) if colored else INK)
                self.digits[exp] = mob
            self.add(mob)
        self.arrange(RIGHT, buff=buff, aligned_edge=DOWN)
        self.sub: MathTex | None = None
        if subscript:
            self.sub = MathTex(str(base), font_size=font_size * 0.42, color=DIM)
            self.sub.next_to(self, RIGHT, buff=0.05, aligned_edge=DOWN).shift(DOWN * font_size / 96 * 0.18)
            self.add(self.sub)

    def digit(self, exp: int) -> MathTex:
        return self.digits[exp]

    def color_places(self) -> "PlaceNumber":
        for exp, mob in self.digits.items():
            mob.set_color(place_color(exp))
        return self


def place_value_tex(exp: int, base: int = 10, style: str = "number") -> str:
    """LaTeX for the value of a place: 100, 0.01, 10^{2}, 10^{-2} or \\tfrac{1}{100}."""
    if style == "power":
        return f"{base}^{{{exp}}}"
    value = Fraction(base) ** exp
    if style == "fraction" and exp < 0:
        return f"\\tfrac{{1}}{{{value.denominator}}}"
    if value.denominator == 1:
        return f"{value.numerator:,}".replace(",", "{,}")
    if base == 10:
        return f"{float(value):.{-exp}f}"
    return f"\\tfrac{{1}}{{{value.denominator}}}"


def expanded_form(
    numeral: str,
    base: int = 10,
    style: str = "number",
    font_size: float = 48,
    skip_zeros: bool = False,
    times: str = "\\times",
) -> MathTex:
    """`386` -> 3 x 100 + 8 x 10 + 6 x 1, each term colored by its place.

    `style`: "number" (100, 10, 1, 0.1), "power" (10^2, 10^1, ...) or "fraction"
    (\\tfrac{1}{10} for places right of the point). The result's `.terms[exp]` is the
    term for that place and `.pluses` the plus signs, for animating term by term.
    """
    parts: list[str] = []
    exps: list[int | None] = []
    for char, exp in zip(numeral, _exps(numeral)):
        if exp is None:
            continue
        if skip_zeros and char == "0":
            continue
        if parts:
            parts.append("+")
            exps.append(None)
        parts.append(f"{char}{times}{place_value_tex(exp, base, style)}")
        exps.append(exp)
    mob = MathTex(*parts, font_size=font_size, color=INK)
    mob.terms = {}
    mob.pluses = []
    for sub, exp in zip(mob.submobjects, exps):
        if exp is None:
            mob.pluses.append(sub)
        else:
            sub.set_color(place_color(exp))
            mob.terms[exp] = sub
    return mob


class PlaceChart(VGroup):
    """Columns for places, headed by a name ("tens"), a power (10^1) or a value (10).

    `PlaceChart([2, 1, 0, -1, -2])`; `.header(exp)` is a column's heading and
    `.cell(exp)` the point where a digit sits under it.
    """

    def __init__(
        self,
        exps: list[int],
        base: int = 10,
        header: str = "name",
        col_width: float = 1.7,
        row_height: float = 1.2,
        font_size: float = 30,
        lines: bool = True,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.exps = list(exps)
        self.base = base
        self.col_width = col_width
        self.headers: dict[int, MathTex | Tex] = {}
        self._x: dict[int, float] = {}
        n = len(self.exps)
        x0 = -(n - 1) * col_width / 2
        for i, exp in enumerate(self.exps):
            x = x0 + i * col_width
            self._x[exp] = x
            if header == "name" and base == 10 and exp in PLACE_NAMES:
                label = Tex(PLACE_NAMES[exp], font_size=font_size, color=place_color(exp))
            elif header == "value":
                label = MathTex(place_value_tex(exp, base, "fraction"), font_size=font_size * 1.3, color=place_color(exp))
            else:
                label = MathTex(f"{base}^{{{exp}}}", font_size=font_size * 1.3, color=place_color(exp))
            if label.width > col_width * 0.92:
                label.scale_to_fit_width(col_width * 0.92)
            label.move_to([x, row_height / 2 + 0.35, 0])
            self.headers[exp] = label
            self.add(label)
        self.rule = Line([x0 - col_width / 2, row_height / 2, 0], [x0 + (n - 0.5) * col_width, row_height / 2, 0], color=DIM, stroke_width=2)
        self.dividers = VGroup(
            *[
                Line([x0 + (i + 0.5) * col_width, row_height / 2 + 0.7, 0], [x0 + (i + 0.5) * col_width, -row_height / 2, 0], color=DIM, stroke_width=1.5)
                for i in range(n - 1)
            ]
        )
        if lines:
            self.add(self.rule, self.dividers)

    def cell(self, exp: int, row: int = 0, gap: float = 0.75) -> list[float]:
        """Where a digit for this place sits: under its heading (follows the chart when it moves)."""
        head = self.headers[exp]
        return [head.get_center()[0], head.get_bottom()[1] - gap - row * gap * 1.1, 0]

    def header(self, exp: int):
        return self.headers[exp]


# ---- base-ten blocks ------------------------------------------------------------------------
UNIT = 0.16


def unit_square(color: str = PLACE_COLORS[0], side: float = UNIT) -> Square:
    return Square(side, stroke_width=1.2, stroke_color=color, fill_color=color, fill_opacity=0.6)


def ten_rod(color: str = PLACE_COLORS[1], side: float = UNIT) -> VGroup:
    """Ten unit squares stacked: one bundle of ten."""
    return VGroup(*[unit_square(color, side) for _ in range(10)]).arrange(UP, buff=0)


def hundred_flat(color: str = PLACE_COLORS[2], side: float = UNIT) -> VGroup:
    """Ten rods side by side: one bundle of a hundred."""
    return VGroup(*[ten_rod(color, side) for _ in range(10)]).arrange(RIGHT, buff=0)


class Blocks(VGroup):
    """`Blocks(3, 8, 6)`: three hundred-flats, eight ten-rods, six units, left to right.

    `.flats`, `.rods` and `.units` are VGroups of the pieces.
    """

    def __init__(self, hundreds: int, tens: int, ones: int, side: float = UNIT, gap: float = 0.45, **kwargs):
        super().__init__(**kwargs)
        self.flats = VGroup(*[hundred_flat(side=side) for _ in range(hundreds)]).arrange(RIGHT, buff=side * 0.8)
        self.rods = VGroup(*[ten_rod(side=side) for _ in range(tens)]).arrange(RIGHT, buff=side * 0.5)
        units = [unit_square(side=side) for _ in range(ones)]
        self.units = VGroup(*units)
        if units:
            self.units.arrange_in_grid(rows=min(len(units), 5), cols=(len(units) + 4) // 5, buff=side * 0.4, flow_order="ul")
        groups = [g for g in (self.flats, self.rods, self.units) if len(g)]
        self.add(*groups)
        self.arrange(RIGHT, buff=gap, aligned_edge=DOWN)


def brace_label(mob, label: str, direction=DOWN, size: float = 32, color: str = INK, math_mode: bool = False) -> VGroup:
    brace = Brace(mob, direction=direction, color=DIM)
    lab = MathTex(label, font_size=size, color=color) if math_mode else Tex(label, font_size=size, color=color)
    lab.next_to(brace, direction, buff=0.12)
    group = VGroup(brace, lab)
    group.brace, group.label = brace, lab
    return group


def credit_card(credit: str, width: float = 12.0, size: float = 40) -> VGroup:
    """The end card: where the lesson comes from.

    The Script's `credit` is LaTeX with one `\\\\` between lines; the first line (the
    work's title) is set large, the rest below it, the last (the institution) dimmed.
    """
    lines = [part.strip() for part in credit.split("\\\\") if part.strip()]
    head = Tex("Based on", font_size=size * 0.75, color=DIM)
    mobs = [Tex(lines[0], font_size=size * 1.35, color=INK)]
    for i, line in enumerate(lines[1:], start=1):
        mobs.append(Tex(line, font_size=size, color=DIM if i == len(lines) - 1 and len(lines) > 2 else INK))
    group = VGroup(head, *mobs).arrange(DOWN, buff=0.32)
    if group.width > width:
        group.scale_to_fit_width(width)
    return group
