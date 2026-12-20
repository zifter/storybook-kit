## MODIFIED Requirements

### Requirement: Self-review report

`story_check.py report <book>` SHALL measure the `auto` rules, read the agent's verdicts for the `judged` rules from the review file, mark rules whose condition does not apply as `n/a`, and print the word count, read-aloud minutes, target, each rule's status and note, a score, `sha256`, `text_sha256`, the hashes of its `inputs` and the new story's missing `prerequisites`. It SHALL not be `ok` while a prerequisite is missing.

#### Scenario: Passing draft

- **WHEN** `report` runs on the fixture's `manuscript/v02.md` with its review file
- **THEN** it scores 25 of 25 applicable rules, 300 words, about 2.3 minutes, and exits 0

#### Scenario: Lullaby draft in a generic forest

- **WHEN** it runs on the fixture's `manuscript/v01.md`
- **THEN** length, sentence length, scene headings and names (`Leva` for `Lev`) fail and the command exits 1

#### Scenario: Draft brief

- **WHEN** the brief's status is `draft` and every rule passes
- **THEN** `prerequisites` names the unconfirmed brief and the command exits 1

### Requirement: Approval check

`approval.py check <book> [--primary | --language <tag>]` SHALL exit 0 only when every requested text is approved and its read-aloud words are unchanged; without `--primary` the requested texts SHALL include every translation language the confirmed brief asks for and does not defer. Links, comments and line wrapping SHALL NOT change the words. Books without `manuscript_approval` SHALL stay valid with `schema_version` 1.

#### Scenario: Text changed after approval

- **WHEN** the approved manuscript's words change, in the same file or in a new version the manifest points to
- **THEN** `check` reports `stale` and exits 1

#### Scenario: Only links added

- **WHEN** a new manuscript version adds character links and line breaks but no words
- **THEN** `check` still reports `approved`

#### Scenario: A requested language without a translation

- **WHEN** the brief asks for `en, ru` and the book has no `ru` translation
- **THEN** `check` lists `ru` as `missing` and exits 1, unless the brief lists `ru` in `Deferred languages`

### Requirement: Illustration gate

The `story-references`, `story-artbook`, `story-render` and `story-imagegen` skills SHALL run `approval.py check` for every requested language before their work and stop when it fails. The `story-artbook` skill SHALL take the style from the brief's Style reference and wait for the owner's choice unless the owner explicitly left it to the agent.

#### Scenario: Render requested before approval

- **WHEN** the owner asks for illustrations and `approval.py check` exits 1
- **THEN** the agent returns to the approval gate instead of composing prompts

### Requirement: Approval in the audit

`audit_project.py` SHALL report an `approval` section with a status, one entry per text and per requested language, problems and warnings. A stale or malformed approval SHALL be a problem; a missing one a warning when render receipts exist. With `--require-approval`, a missing approval, a requested language without a text, and an approved text without a current passing check (except supplied primary text) SHALL be problems.

#### Scenario: Existing book without approval

- **WHEN** the audit runs without `--require-approval` on a book that has no `manuscript_approval`
- **THEN** the approval section is `missing` with no problems and the exit code is unchanged

#### Scenario: Publishing gate

- **WHEN** the audit runs with `--require-approval --quiet` on a book whose translation is not approved
- **THEN** it exits 1 and prints an `approval:` line for that language

#### Scenario: Approved over a failed must

- **WHEN** the owner approved a text whose check report fails R12
- **THEN** `--require-approval` exits 1 naming the text and the failed check

### Requirement: Translation check

`story_check.py translation <book> --language <tag>` SHALL fail on different scene IDs or order, a malformed scene, an untranslated or copied heading or image description, an empty scene, a word count more than 20% outside the target, a read-aloud time outside 0.8-1.25 of the primary, long sentences, lost dialogue, a name without a form or in other scenes than in the primary, a look-alike name, or a missing, incomplete or failed bilingual review.

#### Scenario: Russian translation of the fixture

- **WHEN** `translation --language ru` runs on the fixture
- **THEN** it reports 232 words for a 210-315 target, the same scenes for Lev, Glim and Dad as in English, and exits 0

#### Scenario: Misspelled name and missing scene

- **WHEN** the translation drops S06 and writes `Глимма` for `Глима`
- **THEN** it exits 1 listing the scene difference and the look-alike name

#### Scenario: A little long

- **WHEN** the translation is 22 words over its target and within the margin
- **THEN** it exits 0 with a warning that says "over by 22 words"

#### Scenario: Copied image description

- **WHEN** the Russian S01 keeps the English heading and image description
- **THEN** it exits 1 naming both as copied from the primary

### Requirement: Story rules coverage

The story rules SHALL cover brief match, length within a 20% margin, the exact target length, sentence length, vocabulary, desire, obstacle, an active hero, progress beats for journeys, read-aloud rhythm, dialogue, repetition, safety, kind resolution, a calm bedtime landing, originality, a franchise substitute, public-domain retellings, the real setting, scene headings, visible action, names, facts, scene budget, the cast and the owner's boundaries.

#### Scenario: Franchise creature requested

- **WHEN** the brief records that the owner asked for a Pokémon
- **THEN** the `franchise` rule applies and passes only for an original creature with its own name, look and ability that the owner was told about

#### Scenario: A one-word call

- **WHEN** a creature's call `Хлоп!` is its own sentence in three scenes
- **THEN** the repetition rule R11 passes

#### Scenario: Unsafe behaviour a child might copy

- **WHEN** a scene shows the hero at a cliff edge
- **THEN** the safety rule R12 passes only when an adult makes it safe on the page

#### Scenario: A boundary a picture could break

- **WHEN** the brief avoids snakes and an image description puts a snake in the grass
- **THEN** the boundaries rule R26 fails

### Requirement: Names from the brief and the register

Story rule R21 SHALL check names against the brief's Names and the character register's names and aliases, fail on a look-alike inside a sentence or repeated, a recurring name in neither list nor in the brief's place and cast fields, a rare spelling of such a name, and a name of the brief's Names that is not in the text. A look-alike that only opens a sentence once SHALL be noted, not failed.

#### Scenario: A creature invented while planning

- **WHEN** the text names `Mossbun` in two scenes and the brief's Names does not list it
- **THEN** R21 fails with "not in the brief's Names: Mossbun", and passes once a new brief version lists it

#### Scenario: A typo of an invented name

- **WHEN** `Шуршунчик` occurs three times and `Шуршанчик` once
- **THEN** `Шуршанчик` is reported as a look-alike of `Шуршунчик`

#### Scenario: An ordinary word at a sentence start

- **WHEN** an English sentence starts with "Dead end?" in a book with the name `Dad`
- **THEN** the word is a possible variant and R21 does not fail on it

#### Scenario: A renamed hero

- **WHEN** every `Lev` in the text becomes `Bob`
- **THEN** R21 fails and names `Lev` as missing from the text

### Requirement: Cast and likeness in the brief

The brief SHALL list everyone in the story in `Cast` and say in `Likeness` whether the characters are generic or drawn from photos: who, where the owner keeps the photos (outside the book and every repository), who allowed their use, and which generators may receive them. The brief check SHALL fail on "maybe" in the Cast, a photo likeness missing any of these, a location inside the book, and a person not in the Cast.

#### Scenario: Maybe Mum

- **WHEN** the Cast says `Lev, Dad, maybe Mum`
- **THEN** the brief check exits 1 and says that "maybe" is not an answer

#### Scenario: Photos kept in the book

- **WHEN** Likeness says `from photos: Lev, Dad; photos: references/family/`
- **THEN** the brief check exits 1 and says to keep the photos outside the book folder and the repository

#### Scenario: Consent not recorded

- **WHEN** a photo likeness says who and where but not `consent:` and `backends:`
- **THEN** the brief check exits 1, and the agent stops before using a photo

## ADDED Requirements

### Requirement: One scene grammar for approval and the edition

R19, the translation check and `build_edition.py` SHALL reject, with the line number, a scene heading not in the exact form `## S01 | Heading | Image description`, a duplicate scene ID, a scene without text, and another heading inside the scenes. `build_edition.py` SHALL remove HTML comments before building, so an edition holds only the words the approval covers.

#### Scenario: A scene written as H3

- **WHEN** `## S02` becomes `### S02`
- **THEN** R19 fails and the edition build stops, both naming line 13

#### Scenario: An editorial comment

- **WHEN** a paragraph ends with `<!-- editorial note -->`
- **THEN** neither the HTML nor the external edition contains the note

### Requirement: Checks bound to their inputs

The report SHALL record the hashes of the manuscript, brief, outline, setting, concepts, review and rules it was made from. `approval.py record` SHALL not link a report whose inputs changed since, and the audit SHALL treat such a report as stale. A report pointer left at an older brief or outline version SHALL be a missing prerequisite.

#### Scenario: Brief changed after the check

- **WHEN** the read-aloud time in the brief changes after `report --write`
- **THEN** the approval records no check and warns, and `--require-approval` names the stale report

### Requirement: Confirmed rule conditions

An optional brief field `Conditions` SHALL hold the rule conditions the owner confirmed and SHALL replace the keyword inference; without it the brief check SHALL warn that the conditions were inferred from English and Russian keywords.

#### Scenario: A brief in Spanish

- **WHEN** a brief written in Spanish has no `Conditions` field
- **THEN** the check warns that the conditions were inferred and should be confirmed

### Requirement: Translation freshness

A translation's approval SHALL record the primary's words hash at approval time and SHALL become stale when the primary's words change. A failed check report SHALL be replaceable; a passing one for other words SHALL not.

#### Scenario: The primary changes after both approvals

- **WHEN** the English text changes and only English is approved again
- **THEN** the Russian approval is stale and `--require-approval` fails

### Requirement: Approval of seen words

`approval.py record --expect <text_sha256>` SHALL refuse when the current words differ from the version shown to the owner; `--by` SHALL default to `owner` and `--date` SHALL be a real calendar date.

#### Scenario: Edited in Studio after showing

- **WHEN** the text was edited after it was shown and `--expect` names the shown hash
- **THEN** the record exits 1 and nothing is written

### Requirement: Sources and substitutes in the brief

The brief check SHALL fail when the plot type or genre is a retelling without a Retelling source, when an optional field is present but unanswered, and when a franchise request does not record the owner's agreement.

#### Scenario: Retelling with an open source

- **WHEN** the plot type is a retelling of a folk tale and Retelling source is missing
- **THEN** the check exits 1 and asks for the source

### Requirement: Strict reference audit

With `--require-references`, `audit_project.py` SHALL also fail on a manuscript link to a character card that does not exist, a register scene with no visible or mentioned character and no `reason`, and a book without a world register.

#### Scenario: Broken card link

- **WHEN** the manuscript links `characters/a/gone.md`, which does not exist
- **THEN** `--require-references --quiet` exits 1 naming the line, and the default audit is unchanged

### Requirement: Unknown render outcomes are reconciled first

`generate.py` SHALL never run a `reconcile` job, even with `--retry`. `record_attempt.py --reconciled "<what was checked>"` SHALL mark the job's requested or unknown receipts as not delivered, after which `--retry` may run it.

#### Scenario: Retry with an unknown call

- **WHEN** `generate.py --retry --dry-run` runs with one failed and one unknown job
- **THEN** only the failed job would run, and the unknown one is listed as `reconcile`
