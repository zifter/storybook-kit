# Proposal

## Why

The v0.8.0 story pipeline was dogfooded end to end on a real family bedtime book
(a five-year-old, Russian with an English translation, a real hiking trail). It would
have prevented five of the six earlier mistakes, but it also showed where it breaks:

- The owner's approved, loved text failed a `must` rule: about 1,070 Russian words
  for a "5-10 minute" read scored 11+ minutes at 90 words per minute, so the length
  rule blocked it. The pace was never calibrated, and a text 13% over the range was
  treated like one three times over.
- Nothing asked whether the characters should look like the family, from photos, or
  who exactly is in the story ("maybe Mum"). That is the mistake behind the current
  redraw: two text rewrites and about fifteen scenes.
- The audit crashed on the default macOS `python3` (3.9) with a traceback from
  `hashlib.file_digest`, and the retro timeline reported that crash as a failed audit
  of the book.
- The name checks only know the brief's names, so creatures invented while
  planning were never checked, and the translation check failed a `must` on "Dead
  end?" looking like `Dad`.
- The Kit's own examples put the trail in the wrong region, so an agent copying them
  would research the wrong place.
- Smaller gaps: no route for a book made before v0.8.0, brief parser misses
  (`минут`, `на ночь`, `none (comment)`, a negated "lullaby", the youngest age), a
  report that could not be regenerated after a verdict fix, review files accepted
  without notes, and a retro that missed the abandoned first attempt and accepted
  evidence paths that do not exist.

## What Changes

- **Cast and likeness.** Required brief fields `Cast` and `Likeness`; `story-brief`
  asks who is in the story and whether anyone is drawn from photos (kept outside the
  book and every repository; only their location is recorded). `story-artbook` makes
  a turnaround sheet per character (front, three-quarter both sides, profile, back,
  face close-up) and a height line-up from them; the owner approves them with
  `approval.py record --cast` before any scene, and `story-render` and
  `story-imagegen` check `approval.py check --cast`. Story rule R24 `cast`.
- **Python version.** Every script entry point and `studio.py` stops with a clear
  message below Python 3.11 (the documented minimum) instead of a traceback; the one
  `match` statement becomes `if`s so the files parse on old Pythons; CI runs every
  entry point on 3.9.
- **Length.** Read-aloud paces recalibrated for a parent reading to a child of about
  five (ru 105, en 130 words per minute and the rest in proportion). R02 fails only
  more than 20% outside the target; the new R25 (`should`) holds the exact range and
  says by how much. Owner overrides of `auto` rules in the review file, copied into
  the approval. Optional brief field `Read-aloud pace`.
- **Examples.** The Kit's examples and fixtures use an invented place.
- **Names.** Invented names go into a new brief version at concept choice; R21 reads
  the brief and the character register, fails on a recurring name in neither, and
  treats a sentence-initial one-off look-alike as a possible variant (a warning in
  translations).
- **Legacy route** and **cast-change route** in `story-workflow`, and
  `story_check.py status` to print the stage reached and the next step.
- **Brief parser**: Russian minutes, more bedtime words, negations, `none (comment)`,
  youngest age, open answers like "later", a dated `confirmed`, and "agent's choice".
- **Report**: `--write` replaces a report for unchanged text; the review must name
  its manuscript; malformed verdicts are listed; `text_sha256` added.
- **Retro**: `related_books` and the `related_book` signal, `version:*` events, an
  audit that could not run is not a book problem, `check` verifies evidence and
  proposal files.
- Cheap P3 items: R11 accepts a short call refrain, R12 covers unsafe behaviour a
  child might copy, place identification in `story-research` and
  `story_check.py setting`, the translation version rule, the audit warns on an
  approval over failed rules, on overrides, on renders older than the approval and
  on a stale cast approval, and an outline `Cover` row.
- **Character emotions** (from the owner's review of the same book: every character
  wore the same smile in every scene): an expression sheet per main character in the
  art book, an `Emotion:` line with body language per visible character in every
  scene spec and the default expression in Must not show, an audit `emotions`
  section with `--require-emotions`, the image review check, and a retro pattern.
- Version 0.9.0.

## Unchanged

- Script paths and flags, existing output fields and the exit codes of the audit
  for existing books. `project.json` stays `schema_version` 1; `cast_approval` and
  `manuscript_approval.overrides` are optional and ignored by older readers; Studio
  is not changed (the line-up is a `scene` card, so its board format is the same).
- Existing check reports and approvals stay valid. A brief confirmed with v0.8.0
  fails `story_check.py brief` until a new version records Cast and Likeness, which
  is the question this release adds.
- No personal data enters the repository: fixtures are synthetic and the dogfood
  book is not copied.

## Capabilities

### Modified Capabilities

- `story-generation`: brief fields and check, read-aloud pace and length margin,
  story rules, outline, report and review file, names, translation check, approval
  and audit, cast approval, status and setting commands, fixture.
- `book-retrospective`: timeline (related books, version events, audit errors),
  summary check (evidence and proposal files), failure patterns.
- `kit-distribution`: a clear failure on an old Python; CI on Python 3.9.
