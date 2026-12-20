## MODIFIED Requirements

### Requirement: Evidence timeline

`story-retro/scripts/retro.py timeline <book>` SHALL print JSON with the book's versioned files per family and language, board and review style choices, every render receipt per job with status, style, creation time and selection, comments with a stage, a time-ordered event list, the audit result, look-alike books in other languages (`siblings`), related books (`related_books`), and `signals` with stage, kind, count, evidence and note.

#### Scenario: Seed lessons in the fixture

- **WHEN** `timeline` runs on the fixture book `trail-hike`
- **THEN** `signals` include `brief_revisions` (intake), `manuscript_revisions` (story), `references_revisions` (references), `style_changed` with `pencil -> owner-gouache` (style), `scene_regenerations` (imagegen), `text_feedback_after_renders` (story) and `split_translation` naming `../trail-hike-ru/project.json` (translation)

#### Scenario: A translation entry is not a split

- **WHEN** the other-language version is listed in the book's `translations` instead of being a separate book
- **THEN** no `split_translation` signal is reported

### Requirement: Retro summary format

A retro summary `retro/<YYYY-MM-DD>.json` SHALL have `schema_version` 1, `book`, `date`, `status` (`finished`, `abandoned` or `in-progress`), `report`, `findings` and `proposals`. A finding has a unique `id`, `stage`, `title`, `what_happened`, non-empty book-relative `evidence`, `root_cause`, `cost` with non-negative integer counts and `proposals`. A proposal has a unique `id`, a `story-*` `skill`, a `file` in that skill's folder, `change`, `effect` and `findings`.

#### Scenario: Valid summary

- **WHEN** `retro.py check` runs on the worked example
- **THEN** it prints `retro summary valid` and exits 0

#### Scenario: Invalid summary

- **WHEN** a summary has a finding without evidence and a proposal whose file is outside its skill
- **THEN** `check` exits 1, prints the number of problems and names both

### Requirement: Failure patterns name the preventing rule

The retro format's known failure patterns SHALL name, for each pattern, the Kit rule or gate that prevents it, including a franchise character requested by name, a real-person likeness asked for after the renders, the same face in every scene, and a first attempt abandoned and restarted as another book. The stage checklist SHALL read the brief check, the outline, the `checks/` reports and the approval of books made with the story pipeline.

#### Scenario: Franchise request in a retro

- **WHEN** a retro finds that a requested Pokémon was written into a story
- **THEN** the known failure patterns point it at the brief's Franchise requests and the story rules R15 and R16

#### Scenario: Likeness asked after the renders

- **WHEN** a retro finds that the owner asked for the family's likeness after the scenes were drawn
- **THEN** the known failure patterns point it at the brief's Cast and Likeness, story rule R24 and the cast approval

## ADDED Requirements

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
