---
name: lecture-script
description: Write a Lecture's Script (script.yaml), with the narration for the Master's Scenes and each Short, in a calm, curious explainer voice, with sync Marks for the animation. Use after the Lesson Plan; re-run `check` until it has no errors.
argument-hint: "L###"
---

# Script

Write `content/lectures/L###/script.yaml` from the Lesson Plan. The format is in `lecture_video/script.py`'s docstring; `content/lectures/L001/script.yaml` is a worked example.

## The voice on the page

The narrator is a curious guide talking to *you*, unhurried, not a teacher lecturing. In the spirit of 3Blue1Brown, but in our own words:

- Open on a puzzle or a question, never on a definition. The answer to the central question comes within the first minute, as a promise ("the answer is an idea called place value").
- Motivate, then name. Let the viewer see the pattern before it gets its name. Concrete numbers come before letters.
- Short sentences. One thought per sentence. Ask questions and leave room: a `pause` of 0.6 to 1.0 s after a reveal, 2 to 3 s after "pause and try".
- Turn the Material's exercises into "Your turn" moments, then give the answer.
- No hype ("mind-blowing"), no filler ("basically", "so yeah"), and no claims of personal authority.
- The Master closes by restating the one idea, then a teaser for what comes next (from the Material), then a one-line credit to the book.

## Mechanics

- `say` is spoken exactly as written. Write numbers and symbols in words: "three hundred eighty-six", "ten to the minus two", "one one zero one in binary". `check` refuses digits and math symbols.
- Put a Mark `[[name]]` right before each word the picture should land on: a number appearing, a term lighting up, a transform finishing. Aim for one Mark every 1 to 3 s of speech. Mark names are unique within a line.
- Lines are 1 or 2 sentences (`check` warns past 60 words). Scene ids are `s01`, `s02`, … for the Master and `short1`, … for Shorts; line ids are short (`a`, `b`, … or `hook`).
- Every Scene has `refs`. The top-level `credit` is LaTeX (`\emph{Title}`, by Author (Institution)) and appears on the end card and in each description.
- Each Short's first line is its hook (`id: hook`), with a `summary` for its description.
- Voice: `{voice: am_michael, speed: 0.92}` (about 160 wpm). Audition others with `$PY -m lecture_video voices` (clip at `C:/lecture_video_data/voice-audition/all.wav`).

Run `$PY -m lecture_video check L###` until it shows 0 errors; read the per-scene estimates.
