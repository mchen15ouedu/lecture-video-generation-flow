# Shorts are their own scripts, drawn natively in 9:16

Each Short has its own Lines (a hook in the first sentence, one idea, a payoff) and its own scene, drawn by Manim on an 8 × 14.2 portrait frame. We don't crop the Master: equations and place charts don't survive a center crop (the same reasoning as the media pipeline's ADR 0002), and a Short needs a hook the Master doesn't open with. Shorts get burned-in captions (ASS, from the word timings) in a band kept clear at the bottom fifth of the frame; the Master gets an SRT file instead.

## Consequences

Scene code for a Short must keep its content above the caption band (`self.safe`), which the layout check enforces.
