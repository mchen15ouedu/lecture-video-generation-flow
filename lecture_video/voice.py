"""Narration: the AI voice speaks every Line, and the timing of every word is kept.

The voice is Kokoro-82M (Apache-2.0), run locally: no account, no cost, no clone of
any real person's voice. Each Line is synthesized on its own and cached by its text,
voice and speed, so editing one line re-voices only that line.

`build(script)` writes, per Scene, into the work folder's `voice/`:
- `<scene>.wav`: the Scene's narration (24 kHz mono): lead-in silence, each Line
  followed by its pause, then the tail.
- `<scene>.json`: the Timing. Every Line's start and end, every Mark's moment and
  every word's start and end, in seconds from the Scene's first frame. Scene code
  waits on these, so the animation follows the voice, never the other way round.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from lecture_video import paths
from lecture_video.script import Line, Scene, Script

SR = 24000
ENGINE = "kokoro-82m"
DEFAULT_VOICE = "am_michael"
SILENCE_DB = -45.0  # trim threshold for the silence Kokoro leaves around a line
EDGE_PAD = 0.03  # seconds kept before the first and after the last sound


@dataclass
class Word:
    text: str
    start: float
    end: float


_pipelines: dict[str, object] = {}


def _pipeline(lang: str):
    """One Kokoro pipeline per language code ('a' American, 'b' British English)."""
    if lang not in _pipelines:
        try:  # the OU network inspects TLS; use the Windows certificate store
            import truststore

            truststore.inject_into_ssl()
        except Exception:  # pragma: no cover - not needed off campus
            pass
        from kokoro import KPipeline

        _pipelines[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    return _pipelines[lang]


def _key(text: str, voice: str, speed: float) -> str:
    return hashlib.sha1(f"{ENGINE}|{voice}|{speed:.3f}|{text}".encode()).hexdigest()[:16]


def _trim(audio: np.ndarray, words: list[Word]) -> tuple[np.ndarray, list[Word]]:
    """Cut the silence around the speech, keeping `EDGE_PAD`, and shift the words to match."""
    if not len(audio):
        return audio, words
    win = int(0.01 * SR)
    frames = len(audio) // win
    if frames == 0:
        return audio, words
    rms = np.sqrt(np.mean(audio[: frames * win].reshape(frames, win) ** 2, axis=1) + 1e-12)
    loud = np.nonzero(20 * np.log10(rms) > SILENCE_DB)[0]
    if not len(loud):
        return audio, words
    start = max(0, loud[0] * win - int(EDGE_PAD * SR))
    end = min(len(audio), (loud[-1] + 1) * win + int(EDGE_PAD * SR))
    shift = start / SR
    dur = (end - start) / SR
    moved = [Word(w.text, min(max(0.0, w.start - shift), dur), min(max(0.0, w.end - shift), dur)) for w in words]
    return audio[start:end], moved


def synthesize(text: str, voice: str = DEFAULT_VOICE, speed: float = 1.0) -> tuple[np.ndarray, list[Word]]:
    """Speak `text` once; return the audio (float32, 24 kHz) and each word's timing."""
    pipe = _pipeline(voice[0])
    parts: list[np.ndarray] = []
    words: list[Word] = []
    offset = 0.0
    for result in pipe(text, voice=voice, speed=speed, split_pattern=None):
        audio = result.audio
        if audio is None:
            continue
        audio = audio.detach().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio)
        for token in result.tokens or []:
            if getattr(token, "start_ts", None) is None or getattr(token, "end_ts", None) is None:
                continue
            if not re.search(r"\w", token.text):
                continue
            words.append(Word(token.text, offset + float(token.start_ts), offset + float(token.end_ts)))
        parts.append(audio.astype(np.float32))
        offset += len(audio) / SR
    if not parts:
        raise RuntimeError(f"The voice returned no audio for: {text!r}")
    return _trim(np.concatenate(parts), words)


def voiced_line(line: Line, voice: str, speed: float, cache: Path) -> tuple[np.ndarray, list[Word]]:
    """A Line's audio and words, from the cache when its text, voice and speed are unchanged."""
    import soundfile as sf

    key = _key(line.text, voice, speed)
    wav, meta = cache / f"{key}.wav", cache / f"{key}.json"
    if wav.exists() and meta.exists():
        audio, _ = sf.read(wav, dtype="float32")
        words = [Word(*w) for w in json.loads(meta.read_text(encoding="utf-8"))["words"]]
        return audio, words
    audio, words = synthesize(line.text, voice, speed)
    cache.mkdir(parents=True, exist_ok=True)
    sf.write(wav, audio, SR, subtype="PCM_16")
    meta.write_text(
        json.dumps({"text": line.text, "voice": voice, "speed": speed, "words": [[w.text, w.start, w.end] for w in words]}),
        encoding="utf-8",
    )
    return audio, words


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def word_offsets(text: str, words: list[Word]) -> list[int]:
    """Character offset in `text` where each voiced word starts (-1 if it can't be placed).

    The voice reports words as it read them; walk `text` left to right and find each
    one, so a Mark (a character offset) can be matched to the word it precedes.
    """
    lowered = text.lower()
    offsets: list[int] = []
    pos = 0
    for word in words:
        target = word.text.lower().strip()
        found = lowered.find(target, pos) if target else -1
        if found < 0 or found - pos > 40:
            # Fall back to a match ignoring punctuation and case.
            key = _norm(target)
            found = -1
            if key:
                for m in re.finditer(r"\S+", text[pos:]):
                    if _norm(m.group()).startswith(key) or key.startswith(_norm(m.group()) or "\0"):
                        found = pos + m.start()
                        break
        offsets.append(found)
        if found >= 0:
            pos = found + max(1, len(target))
    return offsets


def mark_times(line: Line, words: list[Word], duration: float) -> dict[str, float]:
    """Seconds from the Line's start at which each of its Marks falls."""
    text = line.text
    offsets = word_offsets(text, words)
    times: dict[str, float] = {}
    for name, at in line.marks:
        if at >= len(text):
            times[name] = duration
            continue
        candidates = [w.start for w, off in zip(words, offsets) if off >= at]
        if candidates:
            times[name] = candidates[0]
        else:  # no word placed after the Mark: estimate by characters
            times[name] = duration * at / max(1, len(text))
    return times


def build_scene(scene: Scene, voice: str, speed: float, cache: Path, fps: int) -> tuple[np.ndarray, dict]:
    """The Scene's narration audio and its Timing."""
    t = scene.lead
    chunks: list[np.ndarray] = [np.zeros(int(round(scene.lead * SR)), dtype=np.float32)]
    lines: list[dict] = []
    for i, line in enumerate(scene.lines):
        audio, words = voiced_line(line, voice, speed, cache)
        dur = len(audio) / SR
        marks = mark_times(line, words, dur)
        lines.append(
            {
                "id": line.id,
                "text": line.text,
                "start": round(t, 4),
                "end": round(t + dur, 4),
                "marks": {name: round(t + s, 4) for name, s in marks.items()},
                "words": [[w.text, round(t + w.start, 4), round(t + w.end, 4)] for w in words],
            }
        )
        chunks.append(audio)
        t += dur
        gap = scene.tail if i == len(scene.lines) - 1 else line.pause
        chunks.append(np.zeros(int(round(gap * SR)), dtype=np.float32))
        t += gap
    audio = np.concatenate(chunks)
    duration = len(audio) / SR
    spoken = sum(l["end"] - l["start"] for l in lines)
    words_total = sum(len(l["text"].split()) for l in lines)
    timing = {
        "scene": scene.id,
        "kind": scene.kind,
        "title": scene.title,
        "voice": voice,
        "speed": speed,
        "fps": fps,
        "duration": round(duration, 4),
        "wpm": round(words_total / spoken * 60, 1) if spoken else None,
        "lines": lines,
    }
    return audio, timing


def build(script: Script, only: list[str] | None = None) -> list[dict]:
    """Voice every Scene (or only the named ones); write each Scene's audio and Timing."""
    import soundfile as sf

    voice = str(script.voice.get("voice", DEFAULT_VOICE))
    speed = float(script.voice.get("speed", 1.0))
    cache = paths.work_dir(script.lecture) / "voice" / "cache"
    out = []
    for scene in script.scenes():
        if only and scene.id not in only:
            continue
        audio, timing = build_scene(scene, voice, speed, cache, script.fps)
        wav = paths.scene_audio(script.lecture, scene.id)
        wav.parent.mkdir(parents=True, exist_ok=True)
        sf.write(wav, audio, SR, subtype="PCM_16")
        paths.timing_path(script.lecture, scene.id).write_text(json.dumps(timing, indent=1), encoding="utf-8")
        out.append(timing)
    return out


def load_timing(lecture: str, scene_id: str) -> dict:
    path = paths.timing_path(lecture, scene_id)
    if not path.exists():
        raise SystemExit(f"No Timing for {scene_id}: run `voice {lecture}` first.")
    return json.loads(path.read_text(encoding="utf-8"))
