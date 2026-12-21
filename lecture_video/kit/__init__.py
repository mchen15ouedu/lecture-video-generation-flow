"""Everything a Lecture scene needs: `from lecture_video.kit import *`.

Re-exports Manim, the house style, the widgets and `NarratedScene`.
See `lecture_video/kit/README.md` for how to write a scene.
"""

from manim import *  # noqa: F401,F403

from lecture_video.kit.narrated import CAPTION_BAND, MARGIN, PORTRAIT, NarratedScene, Timeline  # noqa: F401
from lecture_video.kit.style import *  # noqa: F401,F403
from lecture_video.kit.widgets import (  # noqa: F401
    UNIT,
    Blocks,
    PlaceChart,
    PlaceNumber,
    brace_label,
    credit_card,
    expanded_form,
    hundred_flat,
    math,
    place_value_tex,
    ten_rod,
    text,
    unit_square,
)
