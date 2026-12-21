---
name: lecture-scenes
description: Write and check the Manim scene code for a Lecture's Scenes (Master 16:9 and Shorts 9:16), timed to the voiced narration, then verify each one from its preview render, QA log and contact sheet. Use after `voice`; parallelize across subagents.
argument-hint: "L### [scene ids]"
---

# Scenes

For each Scene, write `content/lectures/L###/scenes/<master|shorts>/<id>.py` with exactly one `class <Id>(NarratedScene)`. **Read `lecture_video/kit/README.md` first**: the clock, layout, house style and widgets. `content/lectures/L001/scenes/master/s01.py` is a worked example.

For each Scene:

1. Read its lines in `script.yaml`, its row in the Lesson Plan, its Material pages (PNG), and its Timing: `C:/lecture_video_data/lectures/L###/voice/<id>.json`. That file holds the line and Mark times you'll wait on.
2. Plan the picture line by line: what's on screen as each Mark's word is spoken. One idea at a time; show where each new thing comes from.
3. Write the code. Anchor every reveal with `self.until("<line>.<mark>", -0.2)`, and end with `self.finish()`.
4. Check it:
   ```bash
   C:/lecture_video_data/venv/Scripts/python.exe -m lecture_video scenes L### <id>
   ```
   Fix crashes (the `error` and `log`), then every `qa` item (`late`, `off_frame`, `caption_band`, `overlap`, `blank`), unless it's deliberate and commented. Then **open the `sheet` PNG** and read each frame against its line. Is what's being said on screen? Is the text readable, inside the frame, and does nothing overlap? Are the numbers right and the colors on the place code? Repeat until it reads right.
5. Keep `picture_seconds` within about 0.5 s of `voice_seconds`. More means the scene runs past its narration.

Rules for parallel agents: each agent writes only its own scene files and never edits `script.yaml`, the kit, or another scene. If a Mark you need is missing, report it rather than editing the Script. Use `--jobs 1` per agent.
