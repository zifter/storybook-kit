# book-retrospective Specification

## Purpose

The book retrospective (`story-retro`) looks back at a finished or abandoned book:
what the Kit stored about how it was made, which process problems caused its rewrites
and regenerations, and which concrete changes to the Kit's skills would prevent them.
It proposes changes and never applies them; its reports and summaries live in the
book's `retro/` folder and can be aggregated across a library.

## Requirements

### Requirement: Retrospective skill

The plugin SHALL provide a skill `story-retro` that, for one book folder and an optional notes file with the owner's feedback, finds process problems by stage: `intake`, `story`, `references`, `style`, `characters`, `imagegen`, `audit`, `translation` or `other`. Each finding SHALL record what happened with evidence paths, the root cause in the process or a named skill, and the cost in rewrites, regenerations or other counts.

#### Scenario: Retro of a finished book

- **WHEN** the user asks for a retrospective of `library/trail-hike` with an owner notes file
- **THEN** the agent writes `library/trail-hike/retro/<date>.md` and `library/trail-hike/retro/<date>.json` with findings grouped by stage

### Requirement: Retrospective only proposes

The retrospective SHALL write only under the book's `retro/` folder and SHALL NOT edit other skills, the book's files, its selections or `project.json`. Each proposal SHALL name the skill, a file inside that skill's folder, the exact text or diff, the expected effect and the findings it addresses.

#### Scenario: Proposal for a missing rule

- **WHEN** a finding's root cause is a missing rule in a skill
- **THEN** the report contains a proposal with that skill's file and the text to add, and no skill file changes

### Requirement: Evidence timeline

`story-retro/scripts/retro.py timeline <book>` SHALL print JSON with the book's versioned files per family and language, board and review style choices, every render receipt per job with status, style, creation time and selection, comments with a stage, a time-ordered event list, the audit result, look-alike books in other languages (`siblings`), related books (`related_books`), and `signals` with stage, kind, count, evidence and note.

#### Scenario: Seed lessons in the fixture

- **WHEN** `timeline` runs on the fixture book `trail-hike`
- **THEN** `signals` include `brief_revisions` (intake), `manuscript_revisions` (story), `references_revisions` (references), `style_changed` with `pencil -> owner-gouache` (style), `scene_regenerations` (imagegen), `text_feedback_after_renders` (story) and `split_translation` naming `../trail-hike-ru/project.json` (translation)

#### Scenario: A translation entry is not a split

- **WHEN** the other-language version is listed in the book's `translations` instead of being a separate book
- **THEN** no `split_translation` signal is reported

### Requirement: Timeline is read-only

`retro.py timeline` SHALL NOT modify the book. `--notes` records the given notes files, `--no-audit` skips running the audit, and `--output` writes the JSON to a new file and fails without writing if that file exists.

#### Scenario: Repeat with the same output

- **WHEN** `timeline` runs twice with the same `--output` inside `retro/`
- **THEN** the first run writes the file, the second exits non-zero, and no other file in the library changes

### Requirement: Retro summary format

A retro summary `retro/<YYYY-MM-DD>.json` SHALL have `schema_version` 1, `book`, `date`, `status` (`finished`, `abandoned` or `in-progress`), `report`, `findings` and `proposals`. A finding has a unique `id`, `stage`, `title`, `what_happened`, non-empty book-relative `evidence`, `root_cause`, `cost` with non-negative integer counts and `proposals`. A proposal has a unique `id`, a `story-*` `skill`, a `file` in that skill's folder, `change`, `effect` and `findings`.

#### Scenario: Valid summary

- **WHEN** `retro.py check` runs on the worked example
- **THEN** it prints `retro summary valid` and exits 0

#### Scenario: Invalid summary

- **WHEN** a summary has a finding without evidence and a proposal whose file is outside its skill
- **THEN** `check` exits 1, prints the number of problems and names both

### Requirement: Aggregation across books

`retro.py aggregate <library>` SHALL read every `<book>/retro/<date>*.json`, list invalid summaries separately, and total findings, rewrites and regenerations by stage and proposals and books by skill.

#### Scenario: Aggregate two books

- **WHEN** two books in a library each have a valid retro summary and one has an invalid one
- **THEN** `aggregate` lists two retros and one invalid file and sums the counts across both books

### Requirement: Worked example from real lessons

The skill SHALL ship a worked example, report and summary, for a synthetic fixture without personal data that reproduces five lessons: a lullaby instead of a hiking adventure, a pine forest instead of a real trail, a pencil style chosen without asking, images before the text was approved, and two books instead of one book with a language switch.

#### Scenario: Example matches the fixture

- **WHEN** the tests run
- **THEN** the example summary passes `check`, has one finding each for `intake`, `references`, `style`, `story` and `translation`, every evidence path exists in the fixture book, and every proposal's file exists in the Kit

### Requirement: Renders before approval signal

`retro.py timeline` SHALL report a `renders_before_approval` signal (stage `story`) that counts the render receipts created before the manuscript's `approved_on`, or every dated receipt when the book has no `manuscript_approval`.

#### Scenario: Book without approval

- **WHEN** `timeline` runs on the fixture book `trail-hike`, which has no `manuscript_approval`
- **THEN** `renders_before_approval` counts all 7 receipts

#### Scenario: Renders after approval

- **WHEN** the book's `manuscript_approval` is dated before every receipt
- **THEN** no `renders_before_approval` signal is reported

### Requirement: Failure patterns name the preventing rule

The retro format's known failure patterns SHALL name, for each pattern, the Kit rule or gate that prevents it, including a franchise character requested by name, a real-person likeness asked for after the renders, the same face in every scene, and a first attempt abandoned and restarted as another book. The stage checklist SHALL read the brief check, the outline, the `checks/` reports and the approval of books made with the story pipeline.

#### Scenario: Franchise request in a retro

- **WHEN** a retro finds that a requested Pokémon was written into a story
- **THEN** the known failure patterns point it at the brief's Franchise requests and the story rules R15 and R16

#### Scenario: Likeness asked after the renders

- **WHEN** a retro finds that the owner asked for the family's likeness after the scenes were drawn
- **THEN** the known failure patterns point it at the brief's Cast and Likeness, story rule R24 and the cast approval

### Requirement: Related books and version events

`retro.py timeline` SHALL list in `related_books` the other books of the library that share the reader, the real place or title and ID words with the book (split translations excluded), with a `related_book` signal at intake, and SHALL add `version:*` events from the modification times of brief, manuscript and scene-spec versions.

#### Scenario: An abandoned first attempt

- **WHEN** the library holds another book whose title shares words with this book's title
- **THEN** `related_books` lists it with the shared words and a `related_book` signal names `../<book>/project.json`

### Requirement: An audit that cannot run is not a book problem

When the audit prints no `audit passed` or `audit failed` line (for example on an old Python), `retro.py timeline` SHALL report `audit` as `ran: false` with an `error` and no `audit_problems` signal.

#### Scenario: The audit crashes

- **WHEN** the audit exits with a traceback
- **THEN** the timeline's `audit` is `ran: false` with the error, and no `audit_problems` signal is reported

### Requirement: Summary evidence exists

`retro.py check` SHALL fail when an evidence path (without its `#<id>`) does not exist in the book folder, which is the folder above `retro/` or `--book`, and when a proposal's file does not exist in the Kit unless the proposal sets `new_file: true`. Without a book folder it SHALL say that the evidence was not checked.

#### Scenario: Evidence that does not exist

- **WHEN** a summary inside a book's `retro/` folder cites `references/NOPE.md`
- **THEN** `check` exits 1 and names the missing path

### Requirement: Private names in saved timelines

The `story-retro` skill SHALL warn that a timeline saved with `--output` can hold private names and SHALL keep them out of the report and the summary.

#### Scenario: Job IDs with first names

- **WHEN** render jobs are named after family members
- **THEN** the report and the summary leave the names out, and the skill says not to share the saved timeline

### Requirement: Reciprocal summary references

`retro.py check` SHALL fail when a finding or proposal has an empty ID, a finding's `proposals` is not a list, or a proposal a finding names does not name that finding back.

#### Scenario: One-way reference

- **WHEN** F2 names P2 but P2's findings do not include F2
- **THEN** `check` exits 1 with "F2: P2 does not name it back in its findings"

### Requirement: Approval timing from the history

The timeline SHALL compare each submitted receipt's time with the first primary approval recorded in `approval_history`, fall back to the date of `manuscript_approval` without a history, skip planned jobs, treat a receipt that records `approved_text_sha256` as made under an approval, and report receipts without a time as `undated_receipts`.

#### Scenario: Same-day call before the approval

- **WHEN** a receipt is created earlier on the day the text is approved
- **THEN** `renders_before_approval` lists it and an undated receipt is listed under `undated_receipts`

### Requirement: Stage artifacts and identity

The timeline SHALL include concepts, outline, setting research and an unversioned current reference file in its versions, list each board's style revisions, and suggest a split translation only when the other book also shares the cast, stored images or the scene shape (scene IDs with the same number of paragraphs).

#### Scenario: Unrelated books with S01-S06

- **WHEN** another book in another language shares only the scene IDs
- **THEN** it is not reported as a split translation

### Requirement: Recurring owner complaints

`retro.py timeline` SHALL classify owner comments by theme (faces and hands, in English and Russian) into a `comment_themes` signal, and emit `recurring_complaint` when one theme appears in comments on two or more dates.

#### Scenario: Same face again after a fix

- **WHEN** the owner commented about the same face on 2026-12-10 and again on 2026-12-19
- **THEN** the timeline has a `recurring_complaint` signal for faces naming both dates

### Requirement: Faces and hands failure patterns

The retro format's known failure patterns SHALL include the same face returning after a fix pass and hands drawn wrong or mirrored, and SHALL name for the same face in every scene the non-neutral turnaround sheet as the only character input and the missing per-image review as the cause.

#### Scenario: Same face after a fix

- **WHEN** a retro finds a `recurring_complaint` about faces
- **THEN** the known failure patterns point it at the review record, the audit's `faces` section and the `--release` gate
