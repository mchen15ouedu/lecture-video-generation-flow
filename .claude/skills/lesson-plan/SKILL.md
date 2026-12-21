---
name: lesson-plan
description: Write a Lecture's Lesson Plan from its ingested Material pages. Covers the central question, the one idea, the Reveal, the concept chain of Master Scenes with Material refs, the Shorts, items beyond the Material, and the visual language. Use after ingest, before the Script.
argument-hint: "L###"
---

# Lesson Plan

Read every ingested page of `C:/lecture_video_data/lectures/L###/material/`: the PNG for math, the TXT for prose. Write `content/lectures/L###/lesson-plan.md` with these sections, in this order (`content/lectures/L001/lesson-plan.md` is a worked example):

1. **Material**: title, author, institution, chapter, PDF pages (and the book's printed pages), stated level.
2. **Audience**: who the Material says it is for.
3. **Central question**: one question a curious viewer would actually ask, answered by the chapter. It becomes the Master's hook.
4. **The one idea**: the chapter's core principle in two or three sentences. Everything in the Master serves it.
5. **Reveal**: the belief a viewer likely holds that the chapter corrects. Set it up early and land it with the Material's own reasoning.
6. **Concept chain**: a table, one row per Master Scene: the question that Scene answers, and its refs (`p<N>`, PDF page counted from 1). Follow the Material's order unless a reorder clearly teaches better (say why). Show, don't tell: motivate before you define, concrete before abstract, the general rule last. Use the Material's own examples and numbers, and turn its exercises into "pause and try" moments with answers.
7. **Shorts**: each one stands alone: a hook in its first sentence, one idea, a payoff, under 60 s. One Short opens on the Reveal.
8. **Beyond the Material (flagged)**: every claim, aside or motivation not in the pages, and every exercise answer you worked out, checked.
9. **Visual language**: the consistent color code (`lecture_video/kit/style.py`) and the recurring pictures (blocks, charts, number lines).

Write it for the creator to skim. Don't use the house style of any other channel by name, and no characters or mascots.
