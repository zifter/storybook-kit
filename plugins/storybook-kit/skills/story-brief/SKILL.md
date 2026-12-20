---
name: story-brief
description: Take the brief for a new story before anything is written. Ask the owner who the story is for, the occasion, read-aloud time, genre, plot type, real places and people, the full cast and whether anyone is drawn from the owner's photos, companions, tone, what to avoid, languages and names, and the style source, then record a confirmed brief/vNN.md. Use at the start of every new book, for a book made before the story pipeline, or when the owner changes the story or its cast.
---

# Story brief

## At a glance

- **Needs:** the owner's request and answers.
- **Stop when:**
  - a field is unanswered or an open question is left.
  - the owner has not confirmed the brief.
- **Leaves:** `brief/vNN.md` with `Status: confirmed <date>`, linked as `artifacts.brief`.

The brief is the contract for the story. Nothing is drafted, outlined or illustrated
until the owner has confirmed it. **Ask every unknown point; never fill one in
silently.** A guess that turns out wrong costs a rewrite (real lessons: a lullaby was
written when an adventure hike was wanted; a generic forest stood in for a real
trail; a style was chosen without asking; two books were made instead of one
multilingual book; the family was asked to look like themselves only after every
scene was drawn, and the cast and the scenes were redone).

`<skill-dir>` is the folder that holds this SKILL.md. Its scripts need Python 3.11 or
newer (`python3 --version`); on an older one they stop with a message naming a newer
interpreter to use.

## 1. Collect

Read what the owner already said, the book's `project.json`, `story.md` and any
earlier brief. Fill the fields of the [brief format](references/brief.md) from it.
For every field still unknown or ambiguous, ask. Ask in one short message, grouped,
with concrete options and your suggestion, for example:

- Who is it for: name and age? Who reads it, and when (bedtime read-aloud, on a
  trip, a gift)?
- How long should reading aloud take, and is that a range, a ceiling or about that
  long? (Suggest a range: 3-5 minutes for ages 3-5, 5-8 minutes for 6-8. "Up to 3
  minutes" is a ceiling: shorter is fine, longer is not.) If two children listen, the
  youngest sets the sentence length: record both ages in Reader.
- What kind of book is it: a story with a hero who wants something (the default), a
  lullaby or poem, nonfiction, or a true family memory (Profile)? Which story rule may
  move for it?
- Is the text new, the owner's own (kept word for word: Text `supplied`), or the
  owner's text adapted by you (`adapted`)? A supplied text skips the questions about
  plot, genre, setting, tone and length.
- Genre and setting: realistic, fantasy, a fairy tale? A real place, or invented?
- Plot type: adventure or journey, quest, everyday story, lullaby, mystery?
  Bedtime reading does not make a story a lullaby: ask.
- Real places or people to use? For a real place: which one exactly (district, start
  point, a map pin), and are there photos of it? Companions, pets or creatures?
- **Who is in the story, all of them?** List the cast (for a family story: is Mum in
  it? a sibling, a grandparent, a pet?). "Maybe" is not an answer: ask until the cast
  is fixed, because a person added later changes the text and every picture.
- **Should the characters look like real people, drawn from photos?** Ask separately:
  should the person be recognisable, or only inspire an agreed fictional design? Who
  may allow each photo to be used (for a child, a parent or guardian), and do they
  agree? Which image generators may receive it? Relative heights (who comes up to
  whose shoulder). Ask for the photos before the art book; they stay private,
  outside the book folder, any repository and every reader edition, and you record
  only where the owner keeps them, the consent and the allowed backends. **Stop
  before using a photo while any of this is open;** offer a fictional design
  instead. If no, the characters are generic.
- Tone, and anything to avoid (fears, topics, words)?
- Languages: one book, or one book in several languages with a language switch?
  Which language is primary (written first)? Several languages are always one book
  with [translations](../story-workflow/references/project.md#translations), never
  separate books.
- Names in each language: the hero's and every named character's form per
  language, including diminutives (`Lev (ru: Лёва)`, `Dad (ru: папа)`).
- Style: does the owner have a reference image or a style in mind, or should you
  propose two or three options later? Record the answer; never choose alone.

If the owner names a copyrighted character or creature (a Pokémon, a cartoon hero),
say that the book will have an **original creature in that spirit** (own name, look,
ability), record it in Franchise requests and that the owner agreed. For a
retelling, record the public-domain source. For a real person, use only what the
owner gives (first name, age, role) and nothing private: no surnames, addresses,
schools or contacts in any book file. The photos for a likeness are never copied
into the book or a repository; the art book draws turnaround sheets from them and
the approved sheets carry the likeness from then on
([story-artbook](../story-artbook/SKILL.md#cast-turnarounds-and-line-up)).

## 2. Write the brief

Write `brief/vNN.md` (the next free number; never overwrite) in the [brief
format](references/brief.md) with `Status: draft` and every remaining question under
`## Open questions`. Point `artifacts.brief` in `project.json` at it. The
[catalog fields](../story-workflow/references/catalog.md) are filled only from the
confirmed version.

## 3. Confirm

Show the brief to the owner as a short list and ask for corrections. When every
question is answered, write the answers into a new version with
`Status: confirmed <YYYY-MM-DD>` and `## Open questions` containing `- none`.
Show the owner the conditions the brief applies (`journey`, `bedtime`, `real-place`,
`franchise`, `retelling`) and record the confirmed set in `Conditions`; the keyword
inference only reads English and Russian. Record `Text: supplied` for the owner's own
text, and any translation language the owner wants later in `Deferred languages`.
Check the new file by its path, then move `artifacts.brief` to it and fill `genre`,
`age` and `language`:

```sh
python3 <skill-dir>/../story-write/scripts/story_check.py brief library/<book-id>/brief/vNN.md
python3 <skill-dir>/../story-write/scripts/story_check.py brief library/<book-id>
```

The second run checks that the book resolves to that file; a report later names a
pointer left at an older version as not ready.

It fails on a missing or unanswered field (`?`, `TBD`, `ask`, `later`, `уточню`,
empty), an open question, a status other than `confirmed <YYYY-MM-DD>`, a language
that is not a BCP 47 tag, a reader without an age, a read-aloud time without minutes
(`5-10 min` and `5-10 минут` both work), a Cast with "maybe", a Likeness from photos
that does not say who or where the photos are kept (or keeps them inside the book),
and a Style reference of "agent's choice" without the owner's words. It warns when a
franchise request does not record the owner's agreement. It prints the word range
per language for the read-aloud time (and the 20% margin of story rule R02), the
youngest reader's age, and which conditional
[story rules](../story-write/references/story-rules.md) apply (`journey`, `bedtime`,
`real-place`, `franchise`, `retelling`); a negated word ("not a lullaby") does not
apply a condition.

## Next

- A real place in Real places: [research it](../story-research/SKILL.md) before any
  writing.
- Then [plan the story](../story-plan/SKILL.md): concepts and outline.
- When the owner changes the premise, the cast or the likeness later, start a new
  brief version and recheck the outline and manuscript against it: a person added
  or removed is a text change that goes through self-review and approval again
  before anything is redrawn.
