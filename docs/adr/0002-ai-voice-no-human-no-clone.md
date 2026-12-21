# An AI voice narrates; no human appears or speaks, and no real voice is cloned

The creator wants lecture videos with no human on screen, narrated in a calm, curious explainer style like 3Blue1Brown's. We narrate with Kokoro-82M (Apache-2.0), run locally on the laptop: no account, no per-minute cost, and word timestamps for every line. We match the *style* (unhurried pace of about 160 wpm, short sentences, questions to the viewer, pauses after a reveal) through the Script's writing and the voice's speed. We do not clone or imitate any real person's voice, Grant Sanderson's included. Each Line is cached by its text, voice and speed, so changing one line re-voices only that line.

Rejected: the creator recording the narration (the media pipeline's ADR 0005), which contradicts "no human". Hosted voices (OpenAI, ElevenLabs, Gemini) would allow style prompts but need a key and a budget. The engine is one module (`voice.py`), so swapping it later is a local change.

## Consequences

Every video's description says the narration is an AI voice. Spoken text is written out in words (`check` refuses digits and math symbols), so the voice never guesses how to read "10⁻²".
