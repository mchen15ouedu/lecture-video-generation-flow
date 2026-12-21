# Writing a scene

A scene is one Python file, `content/lectures/L###/scenes/<master|shorts>/<scene id>.py`, that defines exactly one `class X(NarratedScene)`. It draws the picture for one Scene of the Script, timed to that Scene's narration. The narration is voiced **before** any scene is written, so every Line, Mark and word already has a time in `C:/lecture_video_data/lectures/L###/voice/<scene id>.json`. Read that file first: it has each line's text, start, end, marks and words.

```python
from lecture_video.kit import *          # Manim + house style + widgets + NarratedScene

class S02(NarratedScene):
    def construct(self):
        n = PlaceNumber("386", font_size=160)
        self.until("a.num", -0.3)               # hold until 0.3 s before [[num]] in line a
        self.play(Write(n), run_time=self.left("a.end"))   # finish exactly as line a ends
        self.until("b.three")
        self.play(Indicate(n.digit(2)), run_time=self.span("b.three", "b.eight"))
        self.finish()                           # hold to the end of the narration, fade out
```

## The clock

| call | does |
|---|---|
| `self.until(key, offset=0)` | holds the picture until `key` (+offset s). Logs `late` if the picture is already >0.25 s past it |
| `self.left(key, min_time=0.3)` | seconds from now until `key`, a `run_time` that lands on the word |
| `self.word(line, w, nth=1)` | start time of the nth spoken `w` in a line, for beats without a Mark: `self.until(self.word("e", "ten"), -0.15)` |
| `self.play_until(key, *anims)` | plays `anims` so they end at `key` |
| `self.span(a, b)` | seconds between two keys |
| `self.t(key)` / `self.now` | a key's time / the current time |
| `self.finish()` | holds to the end, fading everything out over the last 0.5 s. **Call it last, always.** |

Keys: `"b"` (line b starts), `"b.end"`, `"b.<mark>"` (the word after `[[mark]]` starts), `"end"` (the Scene's narration ends).

Rules:
- **The picture follows the voice.** Start a reveal 0.1 to 0.3 s *before* its word (`self.until("b.three", -0.2)`), so it lands as the word is said.
- Fixed `run_time`s are fine for small moves (0.4 to 0.9 s), but never chain fixed run_times across a whole line: re-anchor with `until` at every Mark.
- Never `self.wait(x)` with a guessed number. Use `until`.
- **Never leave the screen empty while the voice talks.** When one picture ends, bring in the next as the old one leaves (one `play` with both), or keep the old picture until the next one's word. A new line's first words need something on screen too: the scene's opening included. `scenes` reports each empty stretch over 1 s as `blank`.
- Keep the total of your fixed run_times after a key shorter than the gap to the next key, or the scene logs `late` and the picture drifts behind the voice. `scenes` reports every `late`.

## Layout

- The frame is `self.W` × `self.H`: 14.2 × 8 for the Master (16:9), 8 × 14.2 for a Short (9:16). The origin is the center.
- `self.safe` = `{left, right, top, bottom}` keeps 0.35 margins. **In a Short, the bottom 20 % of the frame is the caption band**: captions are burned in there afterwards, so keep everything above `self.safe["bottom"]` (about −4.4). Center Short content around `self.safe_center` (y ≈ +0.9).
- `self.in_safe(mob)` scales a mobject down (never up) and moves it inside the safe area.
- After every `play`, the scene checks text: `off_frame` (text past the frame edge), `caption_band` (Short text inside the band), `overlap` (two texts covering each other). Fix every one, unless it's on purpose (say a numeral scrolling off screen), and then say so in a comment.
- One idea on screen at a time. Clear the previous picture (FadeOut) before the next idea; don't pile things up.
- Short text sizes: titles 64 to 80, body 44 to 56, numerals 120 to 200. Master text sizes: titles 56 to 72, body 40 to 48, equations 48 to 60, hero numerals 140 to 200.

## House style (3Blue1Brown-like, not a copy)

- Dark stage (`BG`), LaTeX type (`Tex`/`MathTex`, or `text()` / `math()` helpers), clean thin strokes.
- **Color means place**: `place_color(exp)`. Hundreds `BLUE` (2), tens `GREEN` (1), ones `YELLOW` (0), tenths `ORANGE` (−1), hundredths `RED` (−2), thousandths `TEAL` (−3), thousands `PURPLE` (3), ten-thousands `PINK` (4). Base 2 and 5 reuse the same color per exponent. Use `ACCENT` (yellow) for "look here", `DIM` for guides, `BAD` for crossed-out wrong ideas.
- Motion: `Write` for new formulas, `FadeIn(shift=...)` for words, `TransformMatchingTex`/`ReplacementTransform`/`TransformFromCopy` to show that one thing *becomes* another. Show where things come from; don't just make them appear. `Indicate`, `Circumscribe` and `SurroundingRectangle` for emphasis. LaggedStart for lists.
- No characters, mascots, logos or "pi creatures" (that's 3Blue1Brown's own branding). No stock images.
- Every number on screen must match the narration and the Material. Write `700{,}000` for a thousands comma in MathTex.

## Widgets (`lecture_video/kit/widgets.py`)

- `PlaceNumber("386.25", font_size=96, colored=True, base=10, subscript=False)`: each digit a separate MathTex. `.digit(exp)` (e.g. `.digit(2)` is the 3, `.digit(-1)` the 2), `.point`, `.sub` (the base subscript when `subscript=True`). `colored=False` gives plain ink; `.color_places()` colors them.
- `expanded_form("386", style="number"|"power"|"fraction", base=10, font_size=48, skip_zeros=False)`: one MathTex, `3\times 100 + 8\times 10 + 6\times 1`. `.terms[exp]` is each term, `.pluses` the plus signs, colored by place.
- `place_value_tex(exp, base=10, style)`: LaTeX for a place's value (`100`, `0.01`, `10^{-2}`, `\tfrac{1}{100}`).
- `PlaceChart([2, 1, 0, -1], header="name"|"power"|"value", col_width=1.7)`: column headings (`.headers[exp]`) with dividers. Position digits under a heading yourself: `d.next_to(chart.headers[exp], DOWN, buff=0.6)`.
- `Blocks(3, 8, 6)`: base-ten blocks. `.flats` (hundred squares), `.rods` (ten sticks), `.units`. `unit_square()`, `ten_rod()`, `hundred_flat()` make single pieces. `UNIT` is a unit square's side (0.16).
- `brace_label(mob, "label", direction=DOWN, math_mode=False)`: a brace and a label. `.brace`, `.label`.
- `credit_card(credit)`: the "Based on …" end card.
- `text(s, size, color)` (Tex) / `math(s, size, color)` (MathTex).

## Checking your scene

```bash
C:/lecture_video_data/venv/Scripts/python.exe -m lecture_video scenes L001 s02
```

It renders a 480p preview with the narration, then prints `ok`, `qa` (late / off_frame / caption_band / overlap / blank), `picture_seconds` against `voice_seconds`, and `sheet`: a contact sheet PNG of the frame at each Mark (+0.6 s) and at each line's end. The sheet only shows those moments; `blank` covers every frame in between. **Open the sheet and check every frame against its words** (`qa.words_by_line` lists them): is the thing being said on screen, readable, uncluttered, and inside the frame? Fix and re-run until `qa` is empty (or only the deliberate warnings) and the sheet reads right. On a crash, the `error` and the `log` path say why. LaTeX errors show the offending TeX.

Manim CE 0.22 notes: `Cross(mob)`, `SurroundingRectangle(mob, buff=, corner_radius=)`, `Brace`, `Arrow`, `CurvedArrow`, `NumberLine`, `Underline`, `BackgroundRectangle` all exist. `MathTex` splits into submobjects by its separate string arguments: `MathTex("3", r"\times", "100")`[0] is the 3. `TransformMatchingTex` matches those parts by their TeX string.
