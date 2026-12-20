## ADDED Requirements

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

## MODIFIED Requirements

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
