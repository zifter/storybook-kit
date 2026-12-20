---
name: story-retro
description: Run a retrospective on a Storybook Kit book after it is finished or abandoned. Find what went wrong in the process, stage by stage, with evidence and cost, and propose concrete changes to the Kit's skills. Use when the user asks for a retro, a post-mortem, lessons learned, or why a book took so many rewrites or regenerations.
---

# Book retrospective

## At a glance

- **Needs:** a finished or abandoned book.
- **Stop when:**
  - the evidence for a claim is missing: say so instead of guessing.
  - a proposal would edit another skill: propose it, never apply it.
- **Leaves:** `retro/<date>.json` and `.md` in the book.

A retrospective reads what the Kit stored for one book, finds the process problems
behind every rewrite and regeneration, and proposes changes to the Kit's skills. It
**proposes** changes; it never edits another skill, the book's files or its
selections. The only files it writes are in `library/<book-id>/retro/`.

`<skill-dir>` is the folder that holds this SKILL.md. Its scripts need Python 3.11 or
newer (`python3 --version`); on an older one they stop with a message naming a newer
interpreter to use.

## Inputs

- The book folder, `library/<book-id>/` (finished, abandoned or stalled).
- Optional: a notes file or transcript excerpt with the owner's feedback. Quote it in
  the report only as far as it is needed; leave out names, contacts and anything
  private.

## 1. Collect the evidence

```sh
python3 <skill-dir>/scripts/retro.py timeline library/<book-id> --notes <notes.md>
```

It is read-only and prints JSON: every version of the brief, manuscript (per
language), references, art book, board and scene specs; board and review style
choices; every render receipt per job with status, style and the selected attempt;
Studio and art-book comments classified by stage; a dated event list; the current
audit result (`ran: false` with an `error` when the audit itself could not run, which
is not a book problem); other books in the same library that look like this book in
another language (`siblings`) or share its reader, real place or title and ID words
(`related_books`, such as an abandoned first attempt); and `signals`, counts per
stage such as `manuscript_revisions`, `style_changed`, `scene_regenerations`,
`text_feedback_after_renders`, `renders_before_approval` (submitted calls, not
planned jobs, before the first recorded approval in `approval_history`, compared by
time; without a history, before the date of `manuscript_approval`, or with none; a
receipt that names `approved_text_sha256` was made under an approval),
`undated_receipts` (calls with no time, which cannot be placed), `comment_themes`
(owner comments about faces or hands, in English or Russian), `recurring_complaint`
(one such theme on two or more dates: the complaint came back after a fix, so look
for the mechanism, not the symptom), `related_book` and
`split_translation` (only when the other book also shares the cast, the stored images
or the scene shape: the same scene IDs with the same number of paragraphs). The
versions include the brief, concepts, outline, setting research, manuscript,
references (also an unversioned `references/index.md`), art book and board; boards
list their `style_revisions`, and `approval_history` is copied as it is. The
events include `version:brief`, `version:manuscript` and `version:spec` entries from
the files' modification times, so text changes can be placed among the renders; a
copy or a checkout resets those times, so treat them as leads. Add `--no-audit` to
skip the audit and `--output <file>` to save it next to the report. The timeline can
hold private names (job IDs, comments, notes): keep a saved timeline out of anything
shared, and leave the names out of the report.

Signals are leads, not findings. Then read the files they point at, the notes,
`story.md` and `review.md` if present, and for books made with the story pipeline
the brief, `plan/`, the `checks/` reports and the approval.

## 2. Find the problems by stage

Walk the [stage checklist](references/retro-format.md#stage-checklist): intake,
story, references, style, characters, image generation, audit and build, and
translation. Check the [known failure patterns](references/retro-format.md#known-failure-patterns)
first. For each problem record:

- **What happened**, with evidence: book-relative paths, a comment as
  `studio/comments.json#<id>` or `artbook/reviews/v01.json#<id>`, a quote when it
  helps.
- **Root cause** in the process or in a named skill: the rule that was missing,
  ambiguous or skipped. "The model made a mistake" is not a root cause; ask which
  instruction would have prevented it.
- **Cost**: counts from the timeline: manuscript rewrites, regenerations (rejected or
  redone generator calls), extra books, revisions. Count each regeneration once, under
  the finding that caused it.

Generator failures with a successful retry, and choices the owner changed for their
own reasons, are not process problems; mention them without a proposal.

## 3. Propose changes to the Kit

For each root cause in a skill, write one proposal: the skill, the file
(`plugins/storybook-kit/skills/<skill>/SKILL.md` or one of its references), the exact
change as a diff or as the replacement text, and the expected effect on this book's
cost. Prefer a checklist line or a gate in the skill that owns the stage over a
general warning. Do not apply the proposals: the user takes them to a Kit change.

## 4. Write the report

Write `library/<book-id>/retro/<YYYY-MM-DD>.md` in the
[report format](references/retro-format.md#report) and the machine-readable
`library/<book-id>/retro/<YYYY-MM-DD>.json` in the
[summary format](references/retro-format.md#summary-json), then validate it:

```sh
python3 <skill-dir>/scripts/retro.py check library/<book-id>/retro/<date>.json
```

It also checks that every evidence path exists in the book (relative to it,
`../<other-book>/` for another book, `#<id>` ignored) and every proposal file exists
in the Kit; a proposal for a new file sets `"new_file": true`. For a summary outside
its book folder, add `--book library/<book-id>`.

Never overwrite an earlier retro; a second one on the same day is `<date>-2.md`.
Add nothing to `project.json`. Show the user the findings table and the proposals.
[A worked example](references/example/2026-12-20.md) covers five common failures.

To compare books, aggregate every retro in a library by stage and by skill:

```sh
python3 <skill-dir>/scripts/retro.py aggregate library
```
