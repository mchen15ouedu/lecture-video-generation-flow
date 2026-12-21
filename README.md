# Lecture Video

Turns lecture material (a textbook chapter, notes, slides as PDF) into a **narrated, animated lecture video** and a set of **Shorts**. An AI voice narrates and Manim draws every frame, in the style of a 3Blue1Brown-like math explainer. No human appears or speaks.

A sibling of [the media pipeline](../media_pipeline) (scientific-video-generation-flow), and built the same way. Claude Code skills are the agent and do the creative work: reading the Material, the Lesson Plan, the Script, the scene code, and checking the frames. A Python CLI does the fixed steps. Vocabulary is in [GLOSSARY.md](GLOSSARY.md); decisions are in [docs/adr](docs/adr).

```
Material (PDF) ──ingest──▶ page text + pictures
        │  /lesson-plan          central question, one idea, Reveal, concept chain, Shorts
        ▼  /lecture-script       script.yaml: Scenes of spoken Lines with [[Marks]]
     check ──▶ voice             Kokoro AI voice, per line, cached; word-level Timing per Scene
        │  /lecture-scenes       one Manim file per Scene, timed to the voice (parallel agents)
        ▼  scenes                preview render + layout QA + contact sheet the agent reads
     render ──▶ out/L###/master.mp4 (16:9, chapters, SRT) + shorts/*.mp4 (9:16, burned captions)
     package ──▶ out/L###/descriptions/*.txt (title + description)
```

## Run it

In Claude Code, from this folder: `/lecture L002 <path or Drive file> <pages>`. Or the stages by hand:

```bash
PY=C:/lecture_video_data/venv/Scripts/python.exe
$PY -m lecture_video ingest book.pdf L002 --pages 13-20
#   ... the agent writes content/lectures/L002/lesson-plan.md and script.yaml
$PY -m lecture_video check L002
$PY -m lecture_video voice L002
#   ... the agent writes content/lectures/L002/scenes/**.py
$PY -m lecture_video scenes L002            # preview + QA + contact sheets
$PY -m lecture_video render L002 all
$PY -m lecture_video package L002
```

## Setup (once)

- Python 3.13 venv at `C:/lecture_video_data/venv`: `pip install --prefer-binary --only-binary=spacy,thinc,blis manim soundfile pyyaml pymupdf truststore pytest`, then `pip install --ignore-requires-python "kokoro>=0.9.4" "misaki[en]>=0.9.4" loguru` (Kokoro caps Python below 3.13 only because spaCy once lacked 3.13 wheels). Then `pip uninstall -y spacy-curated-transformers curated-transformers curated-tokenizers` (they need `torch.jit.script`, which current torch lacks).
- MiKTeX (LaTeX for Manim) and ffmpeg (`winget install Gyan.FFmpeg`) on PATH.
- First voice run downloads Kokoro-82M (about 330 MB) and spaCy's small English model.

## Costs and limits

Everything runs locally and free: no API keys. Voicing runs at roughly real time on the laptop CPU (about 15 min for a 10-min lecture, cached afterwards). A 480p preview of a scene takes 1 to 3 min, and the final 1080p30 render takes several times that.

## Not built yet

Publishing (YouTube/Instagram) and background music. A publish stage would stop for the creator's yes (the media pipeline's Release Approval).
