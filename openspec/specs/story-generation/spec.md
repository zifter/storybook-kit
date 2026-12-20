# story-generation Specification

## Purpose

How the Kit generates a story before any illustration: a confirmed brief in which
every unknown point was asked, research of real places, concepts the owner chooses
and a beat sheet, a draft checked against explicit story rules with a scored report,
the owner's recorded approval of the full text as the gate before illustration, and
checked translations that stay one book.

## Requirements

### Requirement: Story stages before illustration

The `story-workflow` skill SHALL run a new story through the stages brief (`story-brief`), research of real places (`story-research`), concepts and outline (`story-plan`), draft with self-review (`story-write`), approval (`story-approve`) and translation (`story-translate`) before any illustration stage, and SHALL keep a book in several languages as one book folder with `translations`.

#### Scenario: New picture book from an idea

- **WHEN** the owner asks for a new illustrated story
- **THEN** the agent confirms a brief, researches any real place, lets the owner choose a concept, drafts and self-reviews the manuscript and asks the owner to approve the full text before finding visual references or rendering

#### Scenario: Existing manuscript

- **WHEN** the owner supplies a finished manuscript to illustrate
- **THEN** research, concepts, outline and drafting are skipped and the owner's approval of the text is still recorded before illustration

### Requirement: Brief intake

The `story-brief` skill SHALL ask the owner every unknown point and write `brief/vNN.md` with the fields Reader, Occasion, Read-aloud time, Languages, Genre, Setting, Plot type, Real places, Real people, Companions, Franchise requests, Tone, Avoid, Names and Style reference, a `Status:` line and an `## Open questions` section. It SHALL never fill an unknown point with an assumption.

#### Scenario: Plot type unknown

- **WHEN** the owner asks for a bedtime story about a hike without saying whether it is an adventure or a lullaby
- **THEN** the agent asks, and the brief stays `Status: draft` with the question open until the owner answers

### Requirement: Brief check

`story_check.py brief <book|file>` SHALL fail when a field is missing or unanswered (`?`, `TBD`, `ask`, `unknown` or empty), a question is open, the status is not `confirmed`, a language is not a BCP 47 tag, the reader has no age or the read-aloud time has no minutes. It SHALL print the word range per language and the rule conditions that apply.

#### Scenario: Draft brief with open questions

- **WHEN** `story_check.py brief` runs on a brief with `Status: draft`, `Plot type: TBD` and three open questions
- **THEN** it exits 1 and lists the unanswered field, the status and the open questions

#### Scenario: Confirmed brief

- **WHEN** it runs on a confirmed brief with `Read-aloud time: 2-3 minutes` and `Languages: en, ru`
- **THEN** it exits 0 and prints the targets en 220-330 and ru 180-270 words

### Requirement: Read-aloud time per language

`story_check.py target --minutes N[-M] --language <tags>` SHALL convert a read-aloud time into a word range per language from a documented words-per-minute table (default 100 for an unlisted language), and every command SHALL accept `--wpm` to override the pace.

#### Scenario: Five to seven minutes

- **WHEN** `target --minutes 5-7 --language en ru` runs
- **THEN** it prints en 550-770 and ru 450-630 words

### Requirement: Real setting research

When the confirmed brief names a real place, the `story-research` skill SHALL collect its terrain, plants, landmarks, animals, light and sources, and the things that would be wrong there, into `references/setting-vNN.md` before the story is written, and SHALL ask the owner for photos or a description rather than invent a generic setting when sources are unavailable.

#### Scenario: A named trail

- **WHEN** the brief's Real places names a trail
- **THEN** `references/setting-v01.md` exists before the first concept and the story rule R18 checks that the scenes use it

### Requirement: Story rules as data

The Kit SHALL keep the story rules in `story-write/references/story-rules.json` and `story-rules.md` with the same IDs, each with a key, `check` (`auto` or `judged`), `severity` (`must` or `should`) and `applies` (`always`, `journey`, `bedtime`, `real-place`, `franchise`, `retelling` or `outline`).

#### Scenario: Reference and data agree

- **WHEN** the tests read both files
- **THEN** every rule in the JSON appears in the Markdown table with the same key, check, severity and condition

### Requirement: Story rules coverage

The story rules SHALL cover brief match, length, sentence length, vocabulary, desire, obstacle, an active hero who solves the problem, progress beats for journeys, read-aloud rhythm, dialogue, repetition, safety, kind resolution, a calm bedtime landing, originality, an original creature for a franchise request, public-domain retellings, the researched real setting, scene headings, visible action, names, facts and scene budget.

#### Scenario: Franchise creature requested

- **WHEN** the brief records that the owner asked for a Pokémon
- **THEN** the `franchise` rule applies and passes only for an original creature with its own name, look and ability that the owner was told about

### Requirement: Concepts and outline

The `story-plan` skill SHALL propose two or three concepts (logline, hero goal, key beats, ending) that all match the brief's plot type, wait for the owner's choice or merge, and write a beat sheet with the columns Scene, Spread or Page, Beat, Visible action and Words. `story_check.py outline <book>` SHALL fail on a missing column, a duplicate or malformed scene ID, an empty cell, or a word budget total outside the target.

#### Scenario: Budget over the target

- **WHEN** a beat sheet totals 495 words for a 220-330 word target
- **THEN** `outline` exits 1 with the total and the target

### Requirement: Self-review report

`story_check.py report <book>` SHALL measure the `auto` rules on the current manuscript, read the agent's verdicts for the `judged` rules from `checks/manuscript-vNN.review.json` (or `--review`), mark rules whose condition does not apply as `n/a`, and print the word count, estimated read-aloud minutes, target, each rule's status and note, and a score with the failed `must` and `should` rules.

#### Scenario: Passing draft

- **WHEN** `report` runs on the fixture's `manuscript/v02.md` with its review file
- **THEN** it scores 22 of 22 applicable rules, 300 words, about 2.7 minutes, and exits 0

#### Scenario: Lullaby draft in a generic forest

- **WHEN** it runs on the fixture's `manuscript/v01.md`
- **THEN** length, sentence length, scene headings and names (`Leva` for `Lev`) fail and the command exits 1

### Requirement: Self-review gate and record

A judged rule without a verdict, or with verdicts for another manuscript, SHALL be `unscored`. `report` SHALL exit 1 while an applicable `must` rule is not `pass`, and `--write` SHALL write `checks/manuscript-vNN.json` and `.md` and fail without writing when either exists.

#### Scenario: No review file

- **WHEN** `report` runs without verdicts for the judged rules
- **THEN** the judged `must` rules are `unscored` and the command exits 1

#### Scenario: Report recorded once

- **WHEN** `report --write` runs twice on the same manuscript version
- **THEN** the second run exits 1 and the first report is unchanged

### Requirement: Approval record

The `story-approve` skill SHALL show the owner the full manuscript with its self-review score and record the approval with `approval.py record <book> --by <name> [--language <tag>]` as `manuscript_approval` (`manuscript`, `text_sha256` of the read-aloud words, `approved_on`; optional `approved_by`, `check`, `check_ok`, `note`) at the top level of `project.json` or in the translation entry.

#### Scenario: Owner approves the text

- **WHEN** the owner approves `manuscript/v02.md` after its report passed
- **THEN** `project.json` has `manuscript_approval` naming that file, its words hash, the date and `checks/manuscript-v02.json` with `check_ok` true

### Requirement: Approval check

`approval.py check <book> [--primary | --language <tag>]` SHALL exit 0 only when every requested text is approved and its read-aloud words are unchanged; links, comments and line wrapping SHALL NOT change them. Books without `manuscript_approval` SHALL stay valid with `schema_version` 1.

#### Scenario: Text changed after approval

- **WHEN** the approved manuscript's words change, in the same file or in a new version the manifest points to
- **THEN** `check` reports `stale` and exits 1

#### Scenario: Only links added

- **WHEN** a new manuscript version adds character links and line breaks but no words
- **THEN** `check` still reports `approved`

### Requirement: Illustration gate

The `story-references`, `story-artbook`, `story-render` and `story-imagegen` skills SHALL check the approval of the primary manuscript before their work and stop when it is not current. The `story-artbook` skill SHALL take the style from the brief's Style reference and wait for the owner's choice unless the owner explicitly left it to the agent.

#### Scenario: Render requested before approval

- **WHEN** the owner asks for illustrations and `approval.py check --primary` exits 1
- **THEN** the agent returns to the approval gate instead of composing prompts

### Requirement: Approval in the audit

`audit_project.py` SHALL report an `approval` section with a status (`approved`, `partial`, `missing`, `stale` or `invalid`), one entry per text, problems and warnings. A stale or malformed approval SHALL be a problem; a missing approval SHALL be a warning when render receipts exist, and a problem only with `--require-approval`.

#### Scenario: Existing book without approval

- **WHEN** the audit runs without `--require-approval` on a book that has no `manuscript_approval`
- **THEN** the approval section is `missing` with no problems and the exit code is unchanged

#### Scenario: Publishing gate

- **WHEN** the audit runs with `--require-approval --quiet` on a book whose translation is not approved
- **THEN** it exits 1 and prints an `approval:` line for that language

### Requirement: Translation of the same book

The `story-translate` skill SHALL write each other language as a translation entry of the same book with `manuscript/vNN.<lang>.md`, keeping scene IDs, the brief's per-language name forms, rhythm, refrain and length, and SHALL record the owner's approval per language.

#### Scenario: Two languages in the brief

- **WHEN** the brief lists `en, ru`
- **THEN** the Russian text is an entry of `translations` in the same `project.json`, not a second book folder

### Requirement: Translation check

`story_check.py translation <book> --language <tag>` SHALL fail on different scene IDs or order, an untranslated image description, a word count outside the language's target, a read-aloud time outside 0.8-1.25 of the primary, sentences over the age band, lost dialogue, a name in other scenes than in the primary, or a look-alike name. `--write` SHALL record `checks/manuscript-vNN.<lang>.json` and `.md`.

#### Scenario: Russian translation of the fixture

- **WHEN** `translation --language ru` runs on the fixture
- **THEN** it reports 232 words for a 180-270 target, the same scenes for Lev, Glim and Dad as in English, and exits 0

#### Scenario: Misspelled name and missing scene

- **WHEN** the translation drops S06 and writes `Глимма` for `Глима`
- **THEN** it exits 1 listing the scene difference and the look-alike name

### Requirement: Seed lessons in a synthetic fixture

The tests SHALL use an invented book `tests/fixtures/story/library/glim-trail` without personal data that seeds the lessons: a lullaby written when an adventure hike was wanted, a generic forest instead of the real trail, a style not chosen without asking, the text checked before images, one book in two languages, and a requested Pokémon replaced by an original creature.

#### Scenario: Fixture covers the lessons

- **WHEN** the story tests run
- **THEN** the draft brief fails, the confirmed brief applies the `journey`, `bedtime`, `real-place` and `franchise` rules, the lullaby draft fails and the adventure draft and its translation pass
