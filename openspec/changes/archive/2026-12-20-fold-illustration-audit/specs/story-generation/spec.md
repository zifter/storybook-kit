## ADDED Requirements

### Requirement: Shared board and register schema

The audit, the prompt composer, the study planner and Storybook Studio SHALL validate the art-book board and the character register with one shared schema (`board_schema.py`): key syntax, unique IDs, card kinds `style`, `character`, `scene`, `place` and `prop`, required titles, images and names, and references to existing cards. The audit SHALL report schema problems under `--require-references`.

#### Scenario: A place card

- **WHEN** a board has a `place` card and a register state has no `description`
- **THEN** the audit, the composer and Studio all accept them

#### Scenario: An unknown card kind

- **WHEN** a board card has the kind `landscape`
- **THEN** Studio answers 422 and the audit with `--require-references` fails with the same reason

### Requirement: Studies before scenes

`study_job.py` SHALL add style, sheet, line-up, place, prop and cover jobs to the render plan without a scene; a style study SHALL need no chosen style, and the other kinds SHALL use the chosen style. `study_job.py <book> --next` SHALL list the bootstrap steps and exit 1 naming the first missing one.

#### Scenario: An empty board

- **WHEN** the board has no cards
- **THEN** `--next` exits 1 with `style options` as the next step, and a style study can be planned

### Requirement: Frozen attempts and scoped plans

`compose_prompt.py` SHALL reuse an attempt folder only when its prompt, checks, style, spec copy and ordered inputs with hashes are all identical, and SHALL otherwise write a new `vNN` without changing any existing folder. `--candidate <name>` SHALL add a separate job for the same scene, and `--scope` SHALL keep only the jobs composed in that run and move the others to `retired`.

#### Scenario: A new board version with the same prompt

- **WHEN** only the board version changes and the scene is composed again
- **THEN** a new attempt folder is written and the old folder's files are byte-identical to before

### Requirement: Backend identity

`generate.py` SHALL resolve the backend's effective settings (backend, model, size, quality, command) before planning, list them in `--dry-run` and record them in each receipt as `effective`. A matching result from another backend or other effective settings SHALL be reported as `other_backend` and SHALL run again only with `--rerun-other-backend`.

#### Scenario: Switching to OpenAI

- **WHEN** a job succeeded with the command backend and the dry run uses `--backend openai`
- **THEN** the job is skipped as `other_backend` with the receipt that made it

### Requirement: Output formats and storage failures

Stored images SHALL get the suffix of the format read from their bytes (PNG, JPEG or WebP). An output that is not a complete image SHALL resolve its receipt as `failed` with the reason, keep the bytes beside the receipt, and SHALL NOT stop the rest of the batch from running and being reported.

#### Scenario: A JPEG written to output.png

- **WHEN** a command backend writes a JPEG
- **THEN** the receipt succeeds and the image is stored as `assets/images/<sha256>.jpg`

### Requirement: Host calls with a begin and a finish

`record_attempt.py --begin` SHALL refuse while the job has an unresolved call, open a `requested` receipt with the inputs as they are at the begin, and print the prompt and inputs; `--receipt vNN --image|--failed|--reconciled` SHALL resolve that receipt; `--not-sent <input-id>` SHALL record references the tool could not attach, and such a result SHALL NOT be reused as a complete render.

#### Scenario: A reference not attached

- **WHEN** a host call is finished with `--not-sent wolf/default`
- **THEN** the receipt succeeds with `inputs_not_sent` and the plan reports the job `retry_needed`

### Requirement: Scene spec anchor and visibility

The composer SHALL check a spec's `## Anchor` against the approved text of the scene and stop when it is not there, SHALL name spec sections it does not read, SHALL keep non-bullet criteria, SHALL describe a state without a `prompt` by its `description`, and SHALL stop when a world subject listed as visible does not exist in that scene.

#### Scenario: A wrong anchor

- **WHEN** the anchor quotes words that are not in the scene
- **THEN** composing the scene exits 1 and names the spec

### Requirement: Text origin branches

With `Text: supplied`, the brief SHALL NOT require Occasion, Read-aloud time, Genre, Setting, Plot type, Companions, Franchise requests or Tone, and the report SHALL treat the story-craft rules as advisory. With `Text: adapted`, every field SHALL be required, concepts SHALL NOT be a prerequisite, and an outline SHALL be checked only when there is one.

#### Scenario: A supplied text without a genre

- **WHEN** a confirmed brief with `Text: supplied` has no Genre
- **THEN** the brief check reports no problem

### Requirement: Rule profiles

`story-rules.json` SHALL define profiles (`narrative`, `lyrical`, `explanatory`, `memoir`, and `supplied` from the text origin) with their advisory rules, matching the Markdown table. The brief's optional `Profile` SHALL select one; the report SHALL mark advisory rules, exclude them from `must_failed` and `should_failed`, and list them in `advisory_failed` when they fail.

#### Scenario: A lullaby

- **WHEN** the brief says `Profile: lyrical`
- **THEN** R05, R06 and R07 are advisory in the report

### Requirement: Age source

The report SHALL include `age` with the value R03 uses, its source (the brief's youngest reader, else the catalog age's lower bound, else none) and any conflict between the brief and the catalog.

#### Scenario: Two readers

- **WHEN** the brief's Reader is "Sam, 9 and Mia, 3"
- **THEN** R03 uses 3 from the brief

### Requirement: Read-aloud ceilings and precision

A Read-aloud time given as a ceiling ("up to 3 minutes", "до 3 минут") SHALL target half to all of it with no margin above; a range or an approximate time SHALL keep the 20% margin. Translation time ratios and sentence averages SHALL compare unrounded values.

#### Scenario: Up to three minutes in English

- **WHEN** the brief says "up to 3 minutes" for `en`
- **THEN** the target is 195-390 words and the limit 0-390

### Requirement: Unsegmented languages and refrains

Sentences SHALL also end at `。！？`. For languages written without spaces between words, R02, R03, R11 and R25 SHALL take the review file's verdict on a timed reading instead of the automatic count. A refrain SHALL be repeated in two scenes or more, also in a one-scene book.

#### Scenario: Chinese text

- **WHEN** a `zh` manuscript has two sentences ending in `。`
- **THEN** two sentences are counted and the text is marked as not segmented

### Requirement: Approval history

`approval.py record` SHALL append each manuscript and cast approval to the optional `approval_history` in `project.json` with its UTC `recorded_at`, and receipts SHALL record `approved_text_sha256` and `checks_sha256`.

#### Scenario: Two approvals

- **WHEN** the text is approved twice
- **THEN** `approval_history` has two manuscript events with their times

### Requirement: Skills open with what they need

Every SKILL.md SHALL start with *At a glance*: what it needs, when to stop (one condition per line) and what it leaves. The workflow skill SHALL have a table of resume decisions, and story-plan SHALL record an explicit delegation of the concept choice as the owner's choice.

#### Scenario: Drift test

- **WHEN** a skill lacks *At a glance* with Needs, Stop when and Leaves
- **THEN** the test suite fails
