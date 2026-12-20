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

The `story-brief` skill SHALL ask the owner every unknown point and write `brief/vNN.md` with the fields Reader, Occasion, Read-aloud time, Languages, Genre, Setting, Plot type, Real places, Real people, Cast, Likeness, Companions, Franchise requests, Tone, Avoid, Names and Style reference, a `Status:` line and an `## Open questions` section. It SHALL never fill an unknown point with an assumption.

#### Scenario: Plot type unknown

- **WHEN** the owner asks for a bedtime story about a hike without saying whether it is an adventure or a lullaby
- **THEN** the agent asks, and the brief stays `Status: draft` with the question open until the owner answers

#### Scenario: A family story

- **WHEN** the owner asks for a story about their child and a parent
- **THEN** the agent asks who else is in the story, whether the characters should look like the family from photos, the primary language and each name's form per language, and records the answers before any concept is written

### Requirement: Brief check

`story_check.py brief <book|file>` SHALL fail when a field is missing or unanswered (`?`, `TBD`, `ask`, `unknown`, an answer left for later, or empty), a question is open, the status is not `confirmed` with a valid date, a language is not a BCP 47 tag, the reader has no age or the read-aloud time has no minutes. It SHALL print the word range and its 20% margin per language and the rule conditions that apply.

#### Scenario: Draft brief with open questions

- **WHEN** `story_check.py brief` runs on a brief with `Status: draft`, `Plot type: TBD` and three open questions
- **THEN** it exits 1 and lists the unanswered field, the status and the open questions

#### Scenario: Confirmed brief

- **WHEN** it runs on a confirmed brief with `Read-aloud time: 2-3 minutes` and `Languages: en, ru`
- **THEN** it exits 0 and prints the targets en 260-390 and ru 210-315 words

#### Scenario: Undated confirmation

- **WHEN** the status line is `Status: confirmed 20.12.2026`
- **THEN** it exits 1 and asks for the date as YYYY-MM-DD

### Requirement: Read-aloud time per language

`story_check.py target --minutes N[-M] --language <tags>` SHALL convert a read-aloud time into a word range per language from a documented words-per-minute table for a parent reading aloud to a child of about five (105 for `ru`, 130 for `en`, 120 for an unlisted language). The brief's optional Read-aloud pace SHALL replace the table for that book, and every command SHALL accept `--wpm` to override the pace.

#### Scenario: Five to seven minutes

- **WHEN** `target --minutes 5-7 --language en ru` runs
- **THEN** it prints en 650-910 and ru 525-735 words

#### Scenario: A measured pace

- **WHEN** the brief says `Read-aloud pace: en 100, ru 80` and `Read-aloud time: 2-3 minutes`
- **THEN** the targets are en 200-300 and ru 160-240 words

### Requirement: Real setting research

When the confirmed brief names a real place, the `story-research` skill SHALL first identify the place with the owner when sources show several places with that name, then collect its terrain, plants, landmarks, animals, light, the things that would be wrong there and its sources into `references/setting-vNN.md` before the story is written, and SHALL ask for photos or a description rather than invent a generic setting.

#### Scenario: A named trail

- **WHEN** the brief's Real places names a trail
- **THEN** `references/setting-v01.md` exists before the first concept and the story rule R18 checks that the scenes use it

#### Scenario: Two places with one name

- **WHEN** a search for the trail's name returns two different trails
- **THEN** the agent asks the owner which one (a map pin, the start point) and lists the other under `Not here`

### Requirement: Story rules as data

The Kit SHALL keep the story rules in `story-write/references/story-rules.json` and `story-rules.md` with the same IDs, each with a key, `check` (`auto` or `judged`), `severity` (`must` or `should`) and `applies` (`always`, `journey`, `bedtime`, `real-place`, `franchise`, `retelling` or `outline`).

#### Scenario: Reference and data agree

- **WHEN** the tests read both files
- **THEN** every rule in the JSON appears in the Markdown table with the same key, check, severity and condition

### Requirement: Story rules coverage

The story rules SHALL cover brief match, length within a 20% margin, the exact target length, sentence length, vocabulary, desire, obstacle, an active hero, progress beats for journeys, read-aloud rhythm, dialogue, repetition, safety, kind resolution, a calm bedtime landing, originality, an original creature for a franchise request, public-domain retellings, the real setting, scene headings, visible action, names, facts, scene budget and the cast.

#### Scenario: Franchise creature requested

- **WHEN** the brief records that the owner asked for a Pokémon
- **THEN** the `franchise` rule applies and passes only for an original creature with its own name, look and ability that the owner was told about

#### Scenario: A one-word call

- **WHEN** a creature's call `Хлоп!` is its own sentence in three scenes
- **THEN** the repetition rule R11 passes

#### Scenario: Unsafe behaviour a child might copy

- **WHEN** a scene shows the hero at a cliff edge
- **THEN** the safety rule R12 passes only when an adult makes it safe on the page

### Requirement: Concepts and outline

The `story-plan` skill SHALL propose two or three concepts that all match the brief's plot type, wait for the owner's choice, and write a beat sheet with the columns Scene, Spread or Page, Beat, Visible action and Words and an optional `Cover` row. `story_check.py outline <book>` SHALL fail on a missing column, a duplicate or malformed scene ID named by row number, an empty cell, or a total more than 20% outside the target, and warn on a total just outside it.

#### Scenario: Budget over the target

- **WHEN** a beat sheet totals 495 words for a 260-390 word target
- **THEN** `outline` exits 1 with the total, the target and its margin

#### Scenario: Budget a little over

- **WHEN** a beat sheet with a `Cover` row totals 395 words for a 260-390 word target
- **THEN** `outline` exits 0, warns "over by 5 words" and reports the cover separately

### Requirement: Self-review report

`story_check.py report <book>` SHALL measure the `auto` rules on the current manuscript, read the agent's verdicts for the `judged` rules from `checks/manuscript-vNN.review.json` (or `--review`), mark rules whose condition does not apply as `n/a`, and print the word count, read-aloud minutes, target, each rule's status and note, a score with the failed `must` and `should` rules, the file hash `sha256` and the words hash `text_sha256`.

#### Scenario: Passing draft

- **WHEN** `report` runs on the fixture's `manuscript/v02.md` with its review file
- **THEN** it scores 24 of 24 applicable rules, 300 words, about 2.3 minutes, and exits 0

#### Scenario: Lullaby draft in a generic forest

- **WHEN** it runs on the fixture's `manuscript/v01.md`
- **THEN** length, sentence length, scene headings and names (`Leva` for `Lev`) fail and the command exits 1

### Requirement: Self-review gate and record

A judged rule without a verdict, or with verdicts for another manuscript or a review that names no manuscript, SHALL be `unscored`. `report` SHALL exit 1 while an applicable `must` rule is neither `pass` nor `override`. `--write` SHALL write `checks/manuscript-vNN.json` and `.md`, replace them when they were made for the same manuscript bytes, and fail without writing when they exist for another text.

#### Scenario: No review file

- **WHEN** `report` runs without verdicts for the judged rules
- **THEN** the judged `must` rules are `unscored` and the command exits 1

#### Scenario: Report recorded once

- **WHEN** `report --write` runs again after the manuscript file changed
- **THEN** the second run exits 1 and the first report is unchanged

#### Scenario: A verdict fixed, the text unchanged

- **WHEN** `report --write` runs again after a verdict changed and the manuscript did not
- **THEN** the report is replaced and the output says `replaced`

### Requirement: Approval record

The `story-approve` skill SHALL show the owner the full manuscript with its self-review score and record the approval with `approval.py record <book> --by <name> [--language <tag>]` as `manuscript_approval` (`manuscript`, `text_sha256` of the read-aloud words, `approved_on`; optional `approved_by`, `check`, `check_ok`, `overrides`, `note`) at the top level of `project.json` or in the translation entry.

#### Scenario: Owner approves the text

- **WHEN** the owner approves `manuscript/v02.md` after its report passed
- **THEN** `project.json` has `manuscript_approval` naming that file, its words hash, the date and `checks/manuscript-v02.json` with `check_ok` true

#### Scenario: Approval with an override

- **WHEN** the owner approves a text whose report lists R25 as overridden
- **THEN** `manuscript_approval.overrides` is `["R25"]`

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

`story_check.py translation <book> --language <tag>` SHALL fail on different scene IDs or order, an untranslated image description, a word count more than 20% outside the language's target, a read-aloud time outside 0.8-1.25 of the primary, sentences over the age band, lost dialogue, a name in other scenes than in the primary, or a look-alike name. `--write` SHALL record `checks/manuscript-vNN.<lang>.json` and `.md`.

#### Scenario: Russian translation of the fixture

- **WHEN** `translation --language ru` runs on the fixture
- **THEN** it reports 232 words for a 210-315 target, the same scenes for Lev, Glim and Dad as in English, and exits 0

#### Scenario: Misspelled name and missing scene

- **WHEN** the translation drops S06 and writes `Глимма` for `Глима`
- **THEN** it exits 1 listing the scene difference and the look-alike name

#### Scenario: A little long

- **WHEN** the translation is 22 words over its target and within the margin
- **THEN** it exits 0 with a warning that says "over by 22 words"

### Requirement: Seed lessons in a synthetic fixture

The tests SHALL use an invented book `tests/fixtures/story/library/glim-trail` on an invented place, without personal data, that seeds the lessons: a lullaby instead of an adventure hike, a generic forest instead of the trail, a style not chosen without asking, the text checked before images, one book in two languages, a Pokémon replaced by an original creature, and an open cast with an unanswered likeness.

#### Scenario: Fixture covers the lessons

- **WHEN** the story tests run
- **THEN** the draft brief fails, the confirmed brief applies the `journey`, `bedtime`, `real-place` and `franchise` rules, the lullaby draft fails and the adventure draft and its translation pass

### Requirement: Cast and likeness in the brief

The brief SHALL list everyone in the story in `Cast` and say in `Likeness` whether the characters are generic or drawn from the owner's photos, who, and where the owner keeps the photos, outside the book folder and every repository. `story_check.py brief` SHALL fail on "maybe" in the Cast, a photo likeness without who or where, a location inside the book, and a person in the Likeness who is not in the Cast.

#### Scenario: Maybe Mum

- **WHEN** the Cast says `Lev, Dad, maybe Mum`
- **THEN** the brief check exits 1 and says that "maybe" is not an answer

#### Scenario: Photos kept in the book

- **WHEN** Likeness says `from photos: Lev, Dad; photos: references/family/`
- **THEN** the brief check exits 1 and says to keep the photos outside the book folder and the repository

### Requirement: Brief parser reads the owner's words

The brief check SHALL read minutes written in Russian (`5-10 минут`) and with decimals, apply `bedtime` for `на ночь`, `сон` and `засыпать`, ignore negated words ("not a lullaby"), treat a value starting with `none` or `нет` as none, use the youngest age in Reader, reject a Style reference of "agent's choice" without the owner's words, and warn when a franchise request does not record the owner's agreement.

#### Scenario: The owner's own words

- **WHEN** a confirmed brief says `Read-aloud time: 5-10 минут`, `Occasion: чтение на ночь` and `Real places: none (invented trail)`
- **THEN** it reads 5-10 minutes, applies `bedtime` and does not apply `real-place`

#### Scenario: Two children

- **WHEN** Reader is `Lev, 6, and Mia, 3`
- **THEN** the reader age is 3

### Requirement: Length margin and owner overrides

Story rule R02 SHALL fail only when the word count is more than 20% outside the target range, and R25 (`should`) outside the exact range, each with a note that says by how many words and minutes. The review file MAY hold owner overrides of `auto` rules (`by`, `note`); an overridden failing rule SHALL have the status `override`, be listed in `score.overridden` and not count as failed.

#### Scenario: An approved bedtime text a little long

- **WHEN** a Russian text of 1,074 words is checked against a 5-10 minute read-aloud time
- **THEN** R02 passes and R25 fails with "over by 24 words (about 0.2 min), within the 20% margin"

#### Scenario: The owner keeps the length

- **WHEN** the review file has `overrides: {"R25": {"by": "owner", "note": "..."}}` and R25 fails
- **THEN** R25 has the status `override`, is listed in `score.overridden`, and the report does not list it as failed

### Requirement: Review file validation

The review file SHALL name its manuscript. A verdict that is not an object with a boolean `pass` and a non-empty `note`, a verdict for an unknown rule, and an override of a judged rule SHALL be listed in the report's `review_problems`, and the rule SHALL stay `unscored` or keep its measured status.

#### Scenario: A verdict without a note

- **WHEN** a verdict is `{"pass": true}` or a bare `true`
- **THEN** the rule is `unscored` and `review_problems` names it

### Requirement: Names from the brief and the register

Story rule R21 SHALL check names against the brief's Names and the character register's names and aliases, fail on a look-alike that occurs inside a sentence or more than once, fail on a name that recurs inside sentences in two scenes but is in neither list nor in the brief's place and cast fields, and fail on a rare spelling of such a name. A look-alike that only opens a sentence once SHALL be noted, not failed, here and in the translation check.

#### Scenario: A creature invented while planning

- **WHEN** the text names `Mossbun` in two scenes and the brief's Names does not list it
- **THEN** R21 fails with "not in the brief's Names: Mossbun", and passes once a new brief version lists it

#### Scenario: A typo of an invented name

- **WHEN** `Шуршунчик` occurs three times and `Шуршанчик` once
- **THEN** `Шуршанчик` is reported as a look-alike of `Шуршунчик`

#### Scenario: An ordinary word at a sentence start

- **WHEN** an English sentence starts with "Dead end?" in a book with the name `Dad`
- **THEN** the word is a possible variant and R21 does not fail on it

### Requirement: Invented names go into the brief

The `story-plan` skill SHALL write every name the chosen concept invents into a new brief version with its form per language, so the name and translation checks know it.

#### Scenario: Concept with a creature

- **WHEN** the owner picks a concept with a creature named in it
- **THEN** a new brief version lists the creature in Names and Cast before the draft

### Requirement: Cast turnarounds and line-up before scenes

The `story-artbook` skill SHALL make, before any scene render, a turnaround sheet per character (front, three-quarter left and right, profile, back, face close-up) as its `character` card, and a height line-up from the approved sheets as a `scene` card with the id `lineup`. Photos for a likeness SHALL be used from where the owner keeps them, never stored in the book or a repository; the approved sheets carry the likeness.

#### Scenario: Family likeness

- **WHEN** the brief's Likeness draws Lev and Dad from photos
- **THEN** their turnaround sheets are made from the photos, the photos stay outside the book, and later renders use the sheets

### Requirement: Cast approval gate

`approval.py record --cast` SHALL record the SHA-256 of every character card image and the line-up of the active board in `cast_approval`, and fail without character cards or a line-up. `approval.py check --cast` SHALL exit 0 only while those images are unchanged; `story-render` and `story-imagegen` SHALL run it before the first scene. The audit SHALL show the cast status and warn when it is stale.

#### Scenario: No line-up yet

- **WHEN** `approval.py record --cast` runs on a board with character cards but no `lineup` card
- **THEN** it exits 1 and says the line-up is missing

#### Scenario: A sheet changed after approval

- **WHEN** a character card's image changes after `record --cast`
- **THEN** `check --cast` exits 1 with `stale` naming that card, and the audit warns about it

### Requirement: Approval warnings in the audit

The audit's `approval` section SHALL warn, without changing the exit code, when the primary approval was given over failed rules or owner overrides and when render receipts predate the approval.

#### Scenario: Approved over a failed check after renders

- **WHEN** the owner approved a text whose report failed, and a render receipt is older than the approval
- **THEN** the approval section warns about both and the exit code does not change

### Requirement: Story status

`story_check.py status <book>` SHALL report the stages brief, research, plan, write, approve, translate, cast and illustrate with a status each, the first stage that is not done as `next`, and `legacy: true` for a book made before the story pipeline (a brief pointer outside `brief/`, or a manuscript or renders without `brief/`).

#### Scenario: Book before v0.8.0

- **WHEN** `status` runs on a book whose `artifacts.brief` is `story.md` and which has a manuscript
- **THEN** it reports `legacy: true`, the brief as missing, the plan as skipped, and a `next` step that names the legacy-book route

#### Scenario: New book after its self-review

- **WHEN** the manuscript's report passes and there is no approval
- **THEN** `next` is the approve stage

### Requirement: Legacy and cast-change routes

The `story-workflow` skill SHALL route a legacy book through a confirmed brief and a recorded approval of its current text before any new render, and a change of cast or likeness through a new brief version, write and approval, new turnaround sheets and the cast approval before scenes are redrawn.

#### Scenario: Mum joins the story

- **WHEN** the owner adds a parent to an illustrated book
- **THEN** the brief, the text and its approval, and the cast sheets are redone and approved before any scene is redrawn

### Requirement: Setting check

`story_check.py setting <book|file>` SHALL fail when a section of the setting research (Place, Terrain, Plants, Landmarks, Animals, Light, Not here) is empty or missing, `## Sources` lists nothing, or `## Use in the story` is missing.

#### Scenario: No sources

- **WHEN** the setting research has no source under `## Sources`
- **THEN** `setting` exits 1 and names the missing sources

### Requirement: Invented example places

The Kit's examples, the retro example and the test fixtures SHALL use invented places, so an agent copying an example cannot research a real place in the wrong region.

#### Scenario: Examples are invented

- **WHEN** the tests scan the plugin and the fixtures
- **THEN** no example names the real trail that was once placed in the wrong region

### Requirement: Translation version

The `story-translate` skill SHALL keep an existing translation when a new primary version only adds links, and translate into the new primary's `vNN` when the words change.

#### Scenario: Link-only primary version

- **WHEN** `manuscript/v02.md` only adds character links to `v01.md`
- **THEN** `v01.en.md` stays the translation

### Requirement: Expression sheets

The `story-artbook` skill SHALL make, with the turnaround sheets and before any scene, an expression sheet per main character: eight to ten distinct, labelled emotions, on-model, as a `character` card with the id `<character>-expressions`. `approval.py record --cast` SHALL include it in the cast approval and warn about a main character without one.

#### Scenario: No expression sheet

- **WHEN** the owner approves a cast whose board has Lev's turnaround sheet but no `lev-expressions` card
- **THEN** the approval is recorded with a warning that Lev has no expression sheet

### Requirement: Emotions in scene specs

The `story-write` skill SHALL give every visible character in a scene spec an explicit emotion and body language taken from the text, as a `## Must show` bullet `Emotion: <name> — <emotion>; <body language>`, and a `## Must not show` bullet that rules out the default sheet expression.

#### Scenario: A proud moment

- **WHEN** the text says Lev climbs the last stones by himself and shouts "We did it!"
- **THEN** the spec's Must show has `Emotion: Lev — proud; ...` with body language, and Must not show rules out his default sheet smile

### Requirement: Emotions in the audit

`audit_project.py` SHALL report an `emotions` section from the latest spec of every scene with visible characters in the register, warning when a visible character has no emotion line or no body language, when Must not show does not rule out the default expression, and when one expression fills more than half of a character's or the book's scene emotions across four scenes or more. `--require-emotions` SHALL make these problems.

#### Scenario: The same smile everywhere

- **WHEN** every one of five scene specs gives Lev `smiling`
- **THEN** the `emotions` section warns that `smiling` is in 5 of 5 scene emotions, and with `--require-emotions` the audit fails
