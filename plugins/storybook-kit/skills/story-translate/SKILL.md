---
name: story-translate
description: Translate an approved story into the other languages of the same book. Keep the scene IDs, names, rhythm, refrain and length, record each translation in project.json translations, and check its word count, read-aloud time and name consistency. Use when the brief lists more than one language or the owner asks for another language.
---

# Translate the story

## At a glance

- **Needs:** an approved primary text and the brief's name forms.
- **Stop when:**
  - the primary is not approved, or changed since the translation's source.
  - `story_check.py translation` exits 1.
- **Leaves:** `manuscript/vNN.<lang>.md`, its check and its approval in `translations`.

A book read in several languages is **one book** with
[translations](../story-workflow/references/project.md#translations), never a
second book folder (a real lesson: two books were made instead of one multilingual
book). Translate the approved primary text; a translation of an unapproved draft is
redone when the draft changes.

`<skill-dir>` is the folder that holds this SKILL.md. Its scripts need Python 3.11 or
newer (`python3 --version`); on an older one they stop with a message naming a newer
interpreter to use.

## 1. Prepare

- The languages come from the brief. The book's top-level `language` is the primary
  language, the first one in the brief's Languages; the audit fails a translated book
  without it. Check that the primary manuscript is approved:
  `python3 <skill-dir>/../story-approve/scripts/approval.py check library/<book-id> --primary`.
- Every name in the story has a form in the brief's Names field for this language
  (`Lev (ru: Лёва)`). Ask the owner when a name has several possible forms
  (transliteration or a local diminutive), and record the answer in a new brief
  version.
- Get the word range for the language from
  `python3 <skill-dir>/../story-write/scripts/story_check.py target --minutes <min-max> --language <tag>`
  (the read-aloud time from the brief).

## 2. Translate

Write `manuscript/vNN.<lang>.md` next to the primary version it translates (same
`vNN`). When a new primary version only adds character links or comments (its
approval stays valid), the existing translation stays as it is, with its own `vNN`;
when the primary's words change, translate the changed scenes into a new
translation with the new primary's `vNN`. Keep:

- the same `## S01 | Heading | Image description` headings with the same scene IDs in
  the same order; translate the heading and the image description;
- the names exactly as in the brief, inflected as the language requires;
- the meaning of every scene, its visible action and its page-turn;
- the rhythm: short sentences stay short, dialogue stays dialogue, the refrain
  becomes a refrain in the new language (translate it so it can be chanted, not
  word for word), sound words become the language's own sound words;
- the length: the read-aloud time stays close to the primary.

Follow the [story rules](../story-write/references/story-rules.md) for the reader's
age in this language: vocabulary and sentence length are checked again.

Add or update the entry in `translations` (`language`, `title`, `summary`,
`manuscript`; `translator` and `source` if known) in `project.json`.

## 3. Check

A count cannot judge meaning. Before the check, read the translation side by side
with the primary and write the bilingual review
`checks/manuscript-vNN.<lang>.review.json`:

```json
{
  "manuscript": "manuscript/v02.ru.md",
  "verdicts": {
    "meaning": {"pass": true, "note": "every scene says the same; S03 keeps its question"},
    "facts": {"pass": true, "note": "counts, objects and time of day as in the primary"},
    "names": {"pass": true, "note": "forms from the brief, inflected"},
    "boundaries": {"pass": true, "note": "the brief's Avoid list holds in this language"},
    "rhythm": {"pass": true, "note": "the refrain is chantable"},
    "landing": {"pass": true, "note": "the last scene slows down"}
  }
}
```

```sh
python3 <skill-dir>/../story-write/scripts/story_check.py translation library/<book-id> --language <tag> --write
```

It compares the translation with the primary manuscript and writes
`checks/manuscript-vNN.<lang>.json` and `.md`. It fails when the scene IDs or their
order differ, an image description is not translated, the word count is outside the
target for the language, the read-aloud time is not within 0.8-1.25 of the primary,
sentences are too long for the age, the primary has dialogue and the translation
has none, a name from the brief is missing from a scene where the primary has it or
appears where the primary does not, or a capitalized look-alike of a name appears
(`Глимм` for `Глим`), a name the primary uses has no form for the language in the
brief (write `Lev (ru: Lev)` when it stays the same), a heading or image
description is copied from the primary untranslated, a scene is empty, or the
bilingual review is missing, incomplete or failed. It warns when the word count is outside the target but within
its 20% margin, a scene's length drifts, the refrain is lost, a name has no form for
the language, a recurring name is not in the brief, or a word that only opens a
sentence looks like a name ("Dead end?" next to `Dad`). Fix and check again: a
failed report, or one for the same words, is replaced; a passing report for other
words is not (make a new version). While correcting, run the check without
`--write`.

## 4. Approve

Show the owner the full translation (side by side with the primary when they read
both) and record the approval with
`python3 <skill-dir>/../story-approve/scripts/approval.py record library/<book-id> --by owner --language <tag>`.
Then run the project audit, which checks the translation's scenes and catalog
fields. When illustrations exist, rebuild the edition so every language is in it.
