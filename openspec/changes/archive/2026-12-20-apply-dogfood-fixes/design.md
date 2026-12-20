# Design

## Context

The dogfood report on v0.8.0 lists ten prioritised fixes and a few cheap extras. The
pipeline's structure (brief, research, plan, write, approve, translate, then
illustration) held up; the fixes are about what the brief asks, what the checks
measure, and one new gate before scenes.

## Decisions

### Fail clearly below Python 3.11, do not support 3.9

The README, `openspec/config.yaml`, CI and Studio already say 3.11+. Supporting 3.9
would mean replacing `hashlib.file_digest`, the `match` statement, `X | None`
annotations evaluated at import time, `datetime.UTC`-style APIs in the future, and
testing two floors. Instead every entry point (each script with `__main__`, and
`studio.py`) starts with `import sys` and a version check before any other import,
and exits 1 with the script name, the running version and interpreter, and two ways
to run a newer one. The one `match` statement (`style_status.py`) becomes `if`s, so
every script and module parses on 3.8 syntax and the check is reached. A unit test
parses every script with `feature_version=(3, 8)` and checks the guard's position; a
CI job runs every entry point on 3.9 and requires the message and no traceback.
`retro.py timeline` treats audit output without an `audit passed/failed` line as an
audit that did not run (`ran: false`, `error`), not as a failed book.

### Read-aloud pace and the length margin

The old paces (ru 90, en 110) model a slow, expressive read with long pauses. A
parent reading a picture book to a five-year-old reads faster: the owner-approved
Russian text of about 1,070 words reads in 5-10 minutes, so at least ~107 words per
minute. The table moves to ru 105 and en 130 and keeps the old ratio between
languages (the dogfood book's en/ru word ratio was 1.21; 130/105 = 1.24), so the
translation check's minutes ratio is unaffected. With 105, the approved text is 24
words (about 0.2 minutes) over 5-10 minutes.

R02 stays the `must` length rule, now with a 20% margin on both sides of the range;
the exact range moves to a new `should` rule R25 (`length-target`), whose note says
"over by N words (about M min)". IDs stay stable and sequential; a should failure is
reported, not blocking. The outline budget and the translation check use the same
margin: inside it a warning, beyond it a problem. A measured pace from the owner goes
into the optional brief field `Read-aloud pace` (`110` or `ru 105, en 130`); `--wpm`
still overrides everything.

Owner overrides live in the review file next to the verdicts (`overrides: {R25:
{by, note}}`), because that file is the agent's record of the self-review and is
read on every report. Only `auto` rules can be overridden (judged rules are the
agent's own verdicts). An overridden rule has the status `override` and is listed in
`score.overridden`; `approval.py record` copies the list into
`manuscript_approval.overrides` and the audit warns about it.

### Cast, likeness and the cast gate

`Cast` and `Likeness` are required brief fields, so a confirmed brief always answers
them. The check rejects "maybe" in the Cast, a photo likeness without who or without
where the photos are kept, a location that looks like a path inside the book, and a
person in the Likeness that is not in the Cast.

Photos never enter the book: the art book feeds them to the generator from where the
owner keeps them, and the approved turnaround sheets carry the likeness to every
later render. The turnaround sheet is the existing `character` card (one image with
six views); the height line-up is a `scene` card with the id `lineup`. That keeps the
board format and Studio unchanged (Studio validates `kind` strictly).

`approval.py record --cast` hashes the images of the active board's character cards
and the line-up into `cast_approval`; `check --cast` reports `approved`, `missing`,
`stale` (a card added, removed or changed) or `invalid`. The gate is in the skills
(`story-render`, `story-imagegen`), like the manuscript gate, not in
`compose_prompt.py` or `generate.py`, so scripted use on existing books keeps
working. The audit only warns on a stale cast approval and does not change its exit
code. Story rule R24 (judged, must) checks the text against the Cast.

### Names

The name report gains positions: a capitalized word is `initial` when it opens a
sentence or a quote. A look-alike that only appears sentence-initially and once is a
`possible_variant` (listed, not failed); it is a variant when it occurs inside a
sentence or twice (`Leva` in the fixture is in the heading and the text). Image
descriptions are scanned too. Names come from the brief and the character register
(`name`, `aliases`). A capitalized word inside sentences in two or more scenes that
is not a known name or a word of the brief's Real places, Setting, Companions, Cast
or Real people is `unlisted` and fails R21; a rare spelling of an unlisted name is a
variant. The plan stage writes invented names into a new brief version so they are
known.

### Report rewrite and review validation

`report --write` refused any second write. It now replaces the report when the
existing JSON has the same `sha256` (file bytes), so a verdict fix can be recorded;
a changed text is still refused. The review file must name its manuscript; verdicts
that are not `{pass: bool, note: non-empty}` or name unknown rules are listed in
`review_problems` and stay unscored. `text_sha256` (the approval's hash of the
read-aloud words, now computed in `story_text.words_digest`) is added next to the
file hash `sha256`, which keeps its meaning.

### Status

`story_check.py status` walks brief, research, plan, write, approve, translate, cast
and illustrate and prints each stage's status and the first open one as `next`. A
book is `legacy` when `artifacts.brief` is not under `brief/` (for example
`story.md`) or it has a manuscript or renders but no `brief/` folder; its plan stage
is `skipped`, and `next` points at the legacy route in `story-workflow`.

### Retro

`related_books` compares the reader (brief Reader), the real place (brief Real
places) and title plus ID words (four letters or more) with every other book in the
library, excluding split translations already in `siblings`. Version events use file
modification times; a copy or checkout resets them, so the skill calls them leads.
`check` resolves evidence relative to the summary's book folder (or `--book`),
ignoring `#<id>`, allowing `../<other-book>/`; a proposal's file must exist under the
Kit's `skills/` unless `new_file: true`. Without a book folder it says the evidence
was not checked.

### Emotions

The turnaround sheet fixes identity with one expression, and the scene specs never
named an emotion, so every render inherited the sheet's smile. The expression sheet
is a `character` card (`<character>-expressions`), so it is hashed into the cast
approval with no new board kind; `record --cast` warns (does not fail) about a main
character (visible in two scenes or more in the register) without one, because
minor characters do not need it. The emotion goes into the spec as a Must show
bullet with a fixed prefix (`Emotion: <name> — <emotion>; <body language>`): the
prompt composer already turns Must show bullets into prompt text and review checks,
so the image review checks it with no composer change, and the audit can parse it.
The audit's `emotions` section only warns by default, so existing books keep their
exit code; `--require-emotions` turns the warnings into problems for a new series.
"More than half of four or more" is a simple, explainable threshold for "the same
face throughout".

## Risks

- Faster paces raise every word target by about 15-20%; a book checked with v0.8.0
  near the bottom of its range may now be under it. R02's margin keeps that a
  `should` (R25) unless it is far off.
- The unlisted-name rule can flag a recurring proper noun that is not a character
  (a landmark); naming it in the brief's Setting or Real places makes it known.
- File-time events can mislead after a copy; documented.
