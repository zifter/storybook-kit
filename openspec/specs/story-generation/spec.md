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

### Requirement: Concepts and outline

The `story-plan` skill SHALL propose two or three concepts that all match the brief's plot type, wait for the owner's choice, and write a beat sheet with the columns Scene, Spread or Page, Beat, Visible action and Words and an optional `Cover` row. `story_check.py outline <book>` SHALL fail on a missing column, a duplicate or malformed scene ID named by row number, an empty cell, or a total more than 20% outside the target, and warn on a total just outside it.

#### Scenario: Budget over the target

- **WHEN** a beat sheet totals 495 words for a 260-390 word target
- **THEN** `outline` exits 1 with the total, the target and its margin

#### Scenario: Budget a little over

- **WHEN** a beat sheet with a `Cover` row totals 395 words for a 260-390 word target
- **THEN** `outline` exits 0, warns "over by 5 words" and reports the cover separately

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

### Requirement: Translation of the same book

The `story-translate` skill SHALL write each other language as a translation entry of the same book with `manuscript/vNN.<lang>.md`, keeping scene IDs, the brief's per-language name forms, rhythm, refrain and length, and SHALL record the owner's approval per language.

#### Scenario: Two languages in the brief

- **WHEN** the brief lists `en, ru`
- **THEN** the Russian text is an entry of `translations` in the same `project.json`, not a second book folder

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

### Requirement: Seed lessons in a synthetic fixture

The tests SHALL use an invented book `tests/fixtures/story/library/glim-trail` on an invented place, without personal data, that seeds the lessons: a lullaby instead of an adventure hike, a generic forest instead of the trail, a style not chosen without asking, the text checked before images, one book in two languages, a Pokémon replaced by an original creature, and an open cast with an unanswered likeness.

#### Scenario: Fixture covers the lessons

- **WHEN** the story tests run
- **THEN** the draft brief fails, the confirmed brief applies the `journey`, `bedtime`, `real-place` and `franchise` rules, the lullaby draft fails and the adventure draft and its translation pass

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

The `story-write` skill SHALL give every visible character in a scene spec an explicit emotion and body language taken from the text, as a `## Must show` bullet `Emotion: <name> — <emotion>; <body language>`, and a `## Must not show` bullet per character that names the character and rules out its default sheet expression.

#### Scenario: A proud moment

- **WHEN** the text says Lev climbs the last stones by himself and shouts "We did it!"
- **THEN** the spec's Must show has `Emotion: Lev — proud; ...` with body language, and Must not show rules out his default sheet smile

### Requirement: Emotions in the audit

`audit_project.py` SHALL report an `emotions` section from the latest spec of every scene with visible characters in the register, warning when a visible character has no emotion line or no body language, when no Must not show bullet names the character with its default or turnaround face, and when one expression family dominates (see Expression families). `--require-emotions` and `--release` SHALL make these problems.

#### Scenario: The same smile everywhere

- **WHEN** every one of five scene specs gives Lev `smiling`
- **THEN** the `emotions` section warns that `smiling` is in 5 of 5 scene emotions, and with `--require-emotions` the audit fails

#### Scenario: A vague Must not show

- **WHEN** Must not show only says "exaggerated expressions"
- **THEN** the section warns that it does not rule out Papa's default sheet expression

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

### Requirement: Review record format

Every selected scene image SHALL have a review record `renders/<job>/attempts/vNN.review.json` next to its receipt (next to the image without a receipt) with `schema_version` 1, `receipt`, `image_sha256`, `reviewer` (`agent`, `session`, role `fresh-eyes`), `generator_session`, `faces`, `hands`, `checks`, `verdict` and `overrides`, documented in `project.md`.

#### Scenario: A reviewed attempt

- **WHEN** a reviewer finishes the review of `renders/s04/attempts/v03.json`
- **THEN** `renders/s04/attempts/v03.review.json` holds the SHA-256 of that attempt's image and both sessions

### Requirement: Blind review first

`review_record.py start` SHALL write the record with one empty `faces` entry per visible character and one `hands` entry per character whose hands the spec puts to work, without planned emotions or checks, and SHALL refuse when the reviewer session is the receipt's `generator_session`. `review_record.py compare` SHALL refuse while a face or hand is undescribed, then add the planned emotions and every `checks.json` line.

#### Scenario: Reviewed by the drawing session

- **WHEN** `review_record.py start` runs with the session named in the receipt's `generator_session`
- **THEN** it exits 1 and writes no record

#### Scenario: Plan before the description

- **WHEN** `review_record.py compare` runs while a visible character's observed brows, gaze, mouth or tilt are empty
- **THEN** it exits 1 and asks for the blind description first

### Requirement: Generator session in receipts

`generate.py` and `record_attempt.py` SHALL record the generating agent session as `generator_session` in each receipt from `--session` or `$STORYBOOK_SESSION`.

#### Scenario: Session from the environment

- **WHEN** `record_attempt.py --image` runs with `STORYBOOK_SESSION=gen-env-1`
- **THEN** the receipt has `"generator_session": "gen-env-1"`

### Requirement: Review in the audit

`audit_project.py` SHALL report a `review` section that fails a selected scene image without a record, with a record for other bytes, reviewed by the generating or an unknown session, with a visible character missing from `faces`, a hands defect (fingers other than five, mirrored copy, unclear left and right, wrong palm side), a check without a verdict, or any failure without an owner override. Without `--require-review` or `--release` these SHALL be warnings.

#### Scenario: Mirrored hands marked as a pass

- **WHEN** a record's hands entry for Kid has `mirrored_copy` true and `left_right_clear` false with verdict `pass`
- **THEN** the audit fails with `review: S04: kid hands fail (mirrored copy, left/right unclear)`

#### Scenario: An unreviewed scene

- **WHEN** a selected scene image has no review record
- **THEN** `--release` fails with `review: S06: selected image has no review record`

#### Scenario: A failure the owner accepted

- **WHEN** a check is `fail` and `overrides` names it with `by` `owner` and a note
- **THEN** the check no longer fails the audit, and an override by anyone else does not count

### Requirement: Faces repeated across scenes

`audit_project.py` SHALL report a `faces` section that fails when one character's observed (brows, gaze, mouth) in the review records repeats in more than three scenes, or in three or more scenes that are over 30% of the character's reviewed scenes, unless the owner overrode `faces:<character>:repeat`. A face the reviewer marked `same_as` another scene SHALL fail the `review` section.

#### Scenario: The same face in five scenes

- **WHEN** the review records give Papa brows "one raised", gaze "sideways" and mouth "pursed o" in five of five reviewed scenes
- **THEN** `audit_project.py --release` fails with `faces: papa: same face (one raised, sideways, pursed o) in 5 of 5 scenes`

### Requirement: Fresh-eyes review procedure

The `story-review` skill SHALL require that a generated image is reviewed by another agent or session than the one that generated it, given the image, Anchor, `Emotion:` lines, expression sheet and `checks.json` but not the prompt; that faces and hands are described before the plan is read; and a checklist on the spec's emotion versus the sheet's face, a face repeated in another scene (named), and each hand's fingers, thumb side, palm side, mirroring and arm.

#### Scenario: The agent that drew the scenes

- **WHEN** the agent that generated a batch is asked to review it
- **THEN** the skill sends the review to another session and the record names that session

### Requirement: Expression sheet in the prompt

`compose_prompt.py` SHALL attach a visible character's expression sheet (`<character>-expressions`, role `expressions`) with "use only the row labelled `<emotion>`" from the spec's `Emotion:` line, describe the turnaround sheet as identity only ("do not copy the facial expression or head tilt from this sheet"), and move the `Emotion:` lines from MUST SHOW into a `FACES AND BODY` block after the characters.

#### Scenario: Papa in S04

- **WHEN** S04 shows Papa, surprised, and the board has `papa-expressions`
- **THEN** `inputs.json` contains `papa-expressions` and the prompt names the `surprised` row and a `FACES AND BODY` block before MUST SHOW

### Requirement: Hands in the prompt and the checks

For every visible character whose hands the render brief, Must show or the character's own body language put to work (English or Russian hands words), `compose_prompt.py` SHALL add a line asking for a distinct left and right hand with five fingers and no mirrored copies, and a `hands` check. `checks.json` SHALL list `hands` and `people` (character, emotion, hands).

#### Scenario: Kid pushes a stone

- **WHEN** S04's render brief says Kid pushes the stone with both hands
- **THEN** the prompt's `FACES AND BODY` block has Kid's hands line and `checks.json` has a `hands` check for Kid

### Requirement: Neutral turnaround faces

The `story-artbook` skill SHALL draw every turnaround sheet, its face close-up included, with a neutral face (level brows, eyes forward, mouth closed and relaxed, head straight), and `study_job.py --kind character` SHALL ask for it in the sheet's prompt.

#### Scenario: A turnaround study

- **WHEN** `study_job.py --kind character` plans a turnaround sheet
- **THEN** its prompt asks for a neutral, relaxed face in every view and the close-up

### Requirement: Neutral faces confirmed at the cast approval

`approval.py record --cast` SHALL fail without `--neutral-confirmed` and store `neutral_faces_confirmed`; `approval.py check --cast` SHALL report `unconfirmed` and exit 1 for an approval without it, and the audit SHALL warn about it.

#### Scenario: Neutral faces not confirmed

- **WHEN** `cast_approval` has no `neutral_faces_confirmed`
- **THEN** `check --cast` exits 1 with `unconfirmed`

### Requirement: Expression families

The `emotions` section SHALL count emotion labels by expression family (`story-write/references/expression-families.json`; an unknown label is its own family) and warn when one family fills more than 40% of a character's scene emotions or more than half of the book's across four scenes or more, or four or more of a character's scenes in a row.

#### Scenario: One face under four labels

- **WHEN** Papa's specs say puzzled, curious, thinking and wondering in four of six scenes
- **THEN** the `emotions` section reports one face `thinking` in 4 of 6 scene emotions, and `--release` fails
