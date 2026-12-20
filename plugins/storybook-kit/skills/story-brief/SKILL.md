---
name: story-brief
description: Take the brief for a new story before anything is written. Ask the owner who the story is for, the occasion, read-aloud time, genre, plot type, real places and people, companions, tone, what to avoid, languages and the style source, then record a confirmed brief/vNN.md. Use at the start of every new book or when the owner changes what the story should be.
---

# Story brief

The brief is the contract for the story. Nothing is drafted, outlined or illustrated
until the owner has confirmed it. **Ask every unknown point; never fill one in
silently.** A guess that turns out wrong costs a rewrite (real lessons: a lullaby was
written when an adventure hike was wanted; a generic forest stood in for a real
trail; a style was chosen without asking; two books were made instead of one
multilingual book).

`<skill-dir>` is the folder that holds this SKILL.md.

## 1. Collect

Read what the owner already said, the book's `project.json`, `story.md` and any
earlier brief. Fill the fields of the [brief format](references/brief.md) from it.
For every field still unknown or ambiguous, ask. Ask in one short message, grouped,
with concrete options and your suggestion, for example:

- Who is it for: name and age? Who reads it, and when (bedtime read-aloud, on a
  trip, a gift)?
- How long should reading aloud take? (Suggest a range: 3-5 minutes for ages 3-5,
  5-8 minutes for 6-8.)
- Genre and setting: realistic, fantasy, a fairy tale? A real place, or invented?
- Plot type: adventure or journey, quest, everyday story, lullaby, mystery?
  Bedtime reading does not make a story a lullaby: ask.
- Real places or people to use? Companions, pets or creatures?
- Tone, and anything to avoid (fears, topics, words)?
- Languages: one book, or one book in several languages with a language switch?
  Several languages are always one book with [translations](../story-workflow/references/project.md#translations),
  never separate books.
- Style: does the owner have a reference image or a style in mind, or should you
  propose two or three options later? Record the answer; never choose alone.

If the owner names a copyrighted character or creature (a Pokémon, a cartoon hero),
say that the book will have an **original creature in that spirit** (own name, look,
ability) and record it in Franchise requests. For a retelling, record the
public-domain source. For a real person, use only what the owner gives (first name,
age) and nothing private.

## 2. Write the brief

Write `brief/vNN.md` (the next free number; never overwrite) in the [brief
format](references/brief.md) with `Status: draft` and every remaining question under
`## Open questions`. Point `artifacts.brief` in `project.json` at it and fill the
[catalog fields](../story-workflow/references/catalog.md) `genre`, `age` and
`language` from it.

## 3. Confirm

Show the brief to the owner as a short list and ask for corrections. When every
question is answered, write the answers into a new version with
`Status: confirmed <YYYY-MM-DD>` and `## Open questions` containing `- none`. Then
check it:

```sh
python3 <skill-dir>/../story-write/scripts/story_check.py brief library/<book-id>
```

It fails on a missing or unanswered field (`?`, `TBD`, `ask`, empty), an open
question, a status other than `confirmed`, a language that is not a BCP 47 tag, a
reader without an age or a read-aloud time without minutes. It prints the word
range per language for the read-aloud time and which conditional
[story rules](../story-write/references/story-rules.md) apply (`journey`, `bedtime`,
`real-place`, `franchise`, `retelling`).

## Next

- A real place in Real places: [research it](../story-research/SKILL.md) before any
  writing.
- Then [plan the story](../story-plan/SKILL.md): concepts and outline.
- When the owner changes the premise later, start a new brief version and recheck
  the outline and manuscript against it.
