---
name: lecture
description: Turn lecture material (a PDF chapter, notes or slides) into a narrated, animated lecture video (the Master, 16:9) and Shorts (9:16), with an AI voice and Manim animation and no human on screen. Runs every stage without stopping. Ingest the Material, write the Lesson Plan and Script, voice it, write and check every scene, render, package. Use when asked to make a lecture video from class material, or to resume a Lecture (L###) at any stage.
argument-hint: "L### [material.pdf] [pages] [number of Shorts]"
---

# Lecture: from Material to Master + Shorts

Vocabulary is in `GLOSSARY.md`; decisions in `docs/adr/`. Run every command from the repo root with the venv's Python:

```bash
PY=C:/lecture_video_data/venv/Scripts/python.exe
```

`$PY -m lecture_video status L###` says where a Lecture stands; resume from the first missing stage. The workflow runs end to end; stop only to report a failure you can't fix, or before publishing, which isn't built yet.

## 1. Ingest

Get the Material locally: a path the creator gave, or a Google Drive file through the Drive connector's `download_file_content` (save the PDF into a new empty folder in the scratchpad first). Then:

```bash
$PY -m lecture_video outline <pdf>              # chapters and their pages, if the PDF has bookmarks
$PY -m lecture_video ingest <pdf> L### --pages 8-12
```

If the PDF has no bookmarks, find the chapter's pages from its text (`pdftotext`). Read every page **picture** (`C:/lecture_video_data/lectures/L###/material/p008.png`) for the math, since extracted text often drops symbols, and the text for the prose. Note any watermark or distribution notice: the outputs stay local until the creator confirms the author's permission (ADR 0004).

## 2. Lesson Plan: /lesson-plan

Write `content/lectures/L###/lesson-plan.md` (see that skill).

## 3. Script: /lecture-script

Write `content/lectures/L###/script.yaml` (see that skill), then

```bash
$PY -m lecture_video check L###
```

until it reports 0 errors. The Master runs about 6 to 10 minutes, and each Short under 60 s.

## 4. Voice

```bash
$PY -m lecture_video voice L###        # a few minutes on the CPU; cached per line afterwards
```

It prints each Scene's seconds and the measured words per minute. Editing a Line, or a Mark only, and re-running is cheap. Changing the voice or speed re-voices everything, and the scenes re-time themselves.

## 5. Scenes: /lecture-scenes

Write one Manim file per Scene and check each one with `scenes` and its contact sheet (see that skill). Scenes are independent: write them in parallel with subagents, 3 or 4 at a time (each preview render takes about 1 GB of RAM; keep total local jobs under about 8 GB).

## 6. Render

```bash
$PY -m lecture_video render L### all --jobs 3
```

This gives 1080p Master + Shorts in `out/L###/` (`master.mp4`, `master.srt`, `shorts/short1.mp4` …), levelled to −16 LUFS. Re-render one Scene with `--only s04`; `render L### master` (no `--only`) re-joins the Master. Afterwards, spot-check the finals: grab a few frames with ffmpeg and look at them.

## 7. Package

```bash
$PY -m lecture_video package L###
```

This writes `out/L###/descriptions/<video>.txt`: the title (under 100 characters) and the description, with chapters, the credit and the AI-voice note.

## Report

Give the creator the paths to the Master and each Short, with their lengths. List anything you flagged: Lesson Plan items beyond the Material, `late` or layout warnings you left on purpose, and any distribution notice on the Material. Nothing is published.
