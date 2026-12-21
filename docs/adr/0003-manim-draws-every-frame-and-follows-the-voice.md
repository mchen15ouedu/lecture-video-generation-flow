# Manim draws every frame, and the animation follows the voice

Every frame is drawn by Manim Community Edition: the open-source fork of the engine 3Blue1Brown built, so LaTeX equations, term-by-term transforms and the dark-stage look come with it. Remotion (the media pipeline's renderer) is better at composition but has no LaTeX or math-object model.

The narration is voiced first. Its Timing (when each Line, Mark and word is spoken) drives the scene code: a scene waits for `"b.three"` rather than guessing durations. The clock is Manim's count of frames written, so waits never drift, and a scene that runs behind its words logs `late`. If the voice, its speed or a line changes, re-voicing and re-rendering re-times every animation, with no hand edits.

## Consequences

A Scene's picture length is set by its narration. Picture that runs over is matched with silence when muxed, so later Scenes can't drift. Each Scene renders in its own process, several at once.
