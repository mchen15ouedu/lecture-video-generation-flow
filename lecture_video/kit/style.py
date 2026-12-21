"""The house look: a dark stage, LaTeX type, and one color per place value.

Colors carry meaning and never change within a Lecture: a place keeps its color in
the Master and in every Short, so the viewer learns "blue means hundreds" once.
"""

from __future__ import annotations

BG = "#0F1114"  # near-black stage
INK = "#ECECEC"  # text
DIM = "#7A7F87"  # secondary text, guides, grid lines
ACCENT = "#F7D96F"  # the thing to look at now (yellow)
HIGHLIGHT = "#FFF3B0"
GOOD = "#83C167"
BAD = "#FC6255"

BLUE = "#58C4DD"
TEAL = "#5CD0B3"
GREEN = "#83C167"
YELLOW = "#F7D96F"
ORANGE = "#F2A45A"
RED = "#FC6255"
PINK = "#F38BC1"
PURPLE = "#B189D8"
MAROON = "#C55F73"

# One color per place, by exponent: 10^2 hundreds, 10^0 ones, 10^-1 tenths, ...
# The same exponent keeps its color in any base (2^4 is the same color as 10^4).
PLACE_COLORS = {
    5: MAROON,
    4: PINK,
    3: PURPLE,
    2: BLUE,
    1: GREEN,
    0: YELLOW,
    -1: ORANGE,
    -2: RED,
    -3: TEAL,
}

PLACE_NAMES = {
    4: "ten thousands",
    3: "thousands",
    2: "hundreds",
    1: "tens",
    0: "ones",
    -1: "tenths",
    -2: "hundredths",
    -3: "thousandths",
}


def place_color(exp: int) -> str:
    return PLACE_COLORS.get(exp, INK)


# Pace of motion: unhurried. Most reveals take about one spoken phrase.
QUICK = 0.4
NORMAL = 0.8
SLOW = 1.5
