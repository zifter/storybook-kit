---
name: story-plan
description: Plan a new story from a confirmed brief. Propose two or three short concepts (logline, hero goal, key beats, ending) for the owner to choose or merge, then write a beat sheet that maps scenes to pages and the read-aloud word budget. Use before drafting any new story.
---

# Plan the story

Work from the confirmed [brief](../story-brief/references/brief.md) and, for a real
place, the [setting research](../story-research/SKILL.md). Planning is cheap; a
wrong premise found after drafting costs a rewrite. Follow the
[story rules](../story-write/references/story-rules.md) from the first concept on.

`<skill-dir>` is the folder that holds this SKILL.md.

## 1. Concepts

Write two or three short, genuinely different pitches in `plan/concepts-vNN.md`,
each with:

- **Logline**: one sentence with the hero, the goal and what is in the way.
- **Hero goal**: the concrete thing the child hero wants (R05).
- **Key beats**: four to six, in order; for a journey or quest the setting off, the
  visible stages, the turn, the arrival and the way home (R08).
- **Ending**: how it resolves and, for bedtime, how it lands calmly (R14).

All of them must match the brief's plot type and genre (R01): three takes on the
adventure the owner asked for, not one adventure, one lullaby and one mystery.
Show the pitches to the owner and **wait**: the owner picks one, merges several or
asks for others. Record the choice under `## Choice` in the file and point
`artifacts.concepts` at it. If the owner reserved no choice and said "just write",
pick the one closest to the brief and say which and why.

## 2. Outline

Write the beat sheet `plan/outline-vNN.md` for the chosen concept: a short paragraph
with the target (read-aloud time and the word range per language from
`story_check.py brief`) and the page format, then one table:

```markdown
| Scene | Spread | Beat | Visible action | Words |
| --- | --- | --- | --- | --- |
| S01 | 1 | Desire: reach the top and see the bay | Lev fills his bottle at the fig tree pool | 55 |
| S02 | 2 | Setting off: first stage of the climb | Lev climbs pale stones between juniper | 45 |
```

- **Scene**: a stable scene ID (`S01`...), one per illustrated moment; it becomes the
  manuscript heading and stays with the moment
  ([scene identity](../story-workflow/references/project.md#scene-identity-and-reading-order)).
- **Spread** (or **Page**): where it sits in the book. Plan the cover separately.
- **Beat**: what changes in the story.
- **Visible action**: the one thing a picture shows (R20).
- **Words**: the scene's share of the primary-language budget. The total stays inside
  the target range.

Use the real setting's details in the beats. Check the sheet:

```sh
python3 <skill-dir>/../story-write/scripts/story_check.py outline library/<book-id>
```

It fails on missing columns, duplicate scene IDs, an empty beat, page or action, and
a total outside the target. Point `artifacts.outline` at the file. Show the beat
sheet to the owner when they asked to see it, then [draft](../story-write/SKILL.md).
