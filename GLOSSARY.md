# Lecture Video

Turns lecture material (a textbook chapter, notes, slides as PDF) into a narrated, animated lecture video and a set of Shorts, with no human on screen and no human voice. A sibling of the media pipeline (`../media_pipeline`), built the same way: Claude Code skills are the agent, a Python CLI does the fixed steps.

## Language

**Material**:
The lecture material a Lecture teaches from, usually a PDF. It is the only Source: every claim and every number on screen traces to a Material page.
_Avoid_: Sources (the media pipeline's research Sources), input, content

**Lecture**:
All the work that turns one lesson's Material (say, one chapter) into one Master and its Shorts. Has an id like `L001`.
_Avoid_: Production (media pipeline), project, episode

**Ref**:
A Material page a Scene teaches from, written `p<N>`: the PDF's own page number counted from 1.
_Avoid_: Citation, page label

**Lesson Plan**:
The agent's plan for a Lecture: central question, the one idea, the Reveal, the concept chain (one row per Master Scene, with Refs), the Shorts, what goes beyond the Material (flagged), and the visual language. `content/lectures/L###/lesson-plan.md`.
_Avoid_: Outline, storyboard

**Reveal**:
The belief a viewer likely holds that the lesson corrects (here: "ten to the zero should be zero"). It's set up early and landed with the pattern, and one Short opens on it.

**Script**:
`script.yaml`: the Lecture's title, credit, voice, and its Master Scenes and Shorts, each a list of Lines.

**Scene**:
One stretch of the Script with its own picture: one Manim scene file and one chapter of the Master. Each Short is a single Scene drawn in 9:16.

**Line**:
One spoken sentence or two (`say`), written exactly as it should be spoken: words only, no digits or math symbols.

**Mark**:
`[[name]]` inside a Line: the moment the next word starts. Scene code waits for it (`self.until("b.name")`).

**Timing**:
`voice/<scene>.json`: when every Line, Mark and word of a Scene is spoken, measured from the voiced audio. Scene code is timed only by it.

**Voice**:
The AI narrator (Kokoro-82M, local, Apache-2.0), set per Lecture in the Script (`voice`, `speed`). It is never a clone of a real person.

**Master**:
The full lecture video, 16:9, 1080p: its Scenes joined, with chapters.

**Short**:
A standalone video of under 60 s on one idea, drawn natively in 9:16 with burned-in captions. It is never cropped from the Master.

**Contact sheet**:
A PNG of a rendered Scene's frames at each Mark and each Line's end, labeled, that the agent reads to check the picture against the words.

**Release copy**:
`out/L###/descriptions/<video>.txt`: the title (under 100 characters) and description for each video.

## Relationships

- A **Lecture** teaches from one **Material** range and makes one **Master** and its **Shorts** (six by default).
- A **Script** has **Scenes**, a **Scene** has **Lines**, and a **Line** may hold **Marks**.
- The **Voice** speaks every **Line**; the **Timing** it leaves drives every **Scene**'s animation.
