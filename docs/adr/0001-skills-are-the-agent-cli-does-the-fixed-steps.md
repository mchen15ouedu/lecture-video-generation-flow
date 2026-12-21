# Claude Code skills are the agent; a CLI does the fixed steps

As in the media pipeline (its ADR 0001), the agent is Claude Code itself. The creative steps (reading the Material, the Lesson Plan, the Script, every scene's Manim code, and checking the frames) are skills in `.claude/skills/`. The fixed steps (ingest, voice, render, mux, captions, loudness, release copy) are `python -m lecture_video` commands that the skills call. Unlike the media pipeline, a Lecture runs end to end without stopping, because the creator asked for an automated workflow with no human in the video. The one stop is before anything is published, and no publish step is built yet.

## Consequences

The Script and scene code are ordinary files the creator can read and edit; rerunning a stage picks up their edits. Scenes are independent files, so several agents can write them in parallel.
