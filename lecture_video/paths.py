"""Where a Lecture's files live.

- Text the agent writes (Lesson Plan, Script, scene code) lives in the repo under
  `content/lectures/L###/`, so it is versioned with the pipeline if the creator wants.
- Heavy work files (material pages, voice audio, Manim renders) live in the data
  folder, outside OneDrive: `C:/lecture_video_data/lectures/L###/`. Override with
  the `LECTURE_VIDEO_DATA` environment variable.
- Finished videos and their release files go to `out/L###/` in the repo (ignored by git).
"""

from __future__ import annotations

import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("LECTURE_VIDEO_DATA", "C:/lecture_video_data"))
LECTURE_ID = re.compile(r"^L\d{3}$")


def check_id(lecture: str) -> str:
    if not LECTURE_ID.match(lecture):
        raise SystemExit(f"Lecture ids look like L001, not {lecture!r}.")
    return lecture


def content_dir(lecture: str) -> Path:
    """Lesson Plan, Script and scene code: the agent's text."""
    return REPO / "content" / "lectures" / check_id(lecture)


def work_dir(lecture: str) -> Path:
    """Material pages, voice audio and renders: heavy, regenerable."""
    return DATA / "lectures" / check_id(lecture)


def out_dir(lecture: str) -> Path:
    """Finished Master, Shorts, captions and release copy."""
    return REPO / "out" / check_id(lecture)


def script_path(lecture: str) -> Path:
    return content_dir(lecture) / "script.yaml"


def scene_file(lecture: str, kind: str, scene_id: str) -> Path:
    return content_dir(lecture) / "scenes" / kind / f"{scene_id}.py"


def timing_path(lecture: str, scene_id: str) -> Path:
    return work_dir(lecture) / "voice" / f"{scene_id}.json"


def scene_audio(lecture: str, scene_id: str) -> Path:
    return work_dir(lecture) / "voice" / f"{scene_id}.wav"
