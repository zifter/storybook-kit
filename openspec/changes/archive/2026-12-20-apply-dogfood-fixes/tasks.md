# Tasks

## 1. Brief, cast and likeness (fix 1)

- [x] 1.1 Required brief fields Cast and Likeness, optional Read-aloud pace, in `story_text.py` and `story-brief/references/brief.md`
- [x] 1.2 `story-brief` questions: full cast, likeness from photos (private, outside the repository), relative heights, primary language, names per language, which place exactly
- [x] 1.3 Brief check: "maybe" in Cast, photo likeness without who or where, photos inside the book, Likeness person not in Cast
- [x] 1.4 `story-artbook` turnaround sheets and height line-up before scenes; `artbook-board.md` `lineup` card
- [x] 1.5 `approval.py record --cast` / `check --cast`, `cast_approval`; gate in `story-render` and `story-imagegen`; `story-references` likeness entry
- [x] 1.6 Story rule R24 `cast`

## 2. Python version (fix 2)

- [x] 2.1 Version guard at the top of every entry point and `studio.py`; `style_status.py` without `match`
- [x] 2.2 Unit test: guard position and Python 3.8 parse; runtime check when an old Python is present
- [x] 2.3 CI job running every entry point on Python 3.9
- [x] 2.4 README and skills: Python 3.11+ and how to check

## 3. Length (fix 3)

- [x] 3.1 Recalibrated read-aloud paces; brief Read-aloud pace
- [x] 3.2 R02 with a 20% margin, R25 `length-target`, "over by N words" notes; translation and outline use the margin
- [x] 3.3 Owner overrides in the review file, `score.overridden`, `manuscript_approval.overrides`, audit warning

## 4. Examples (fix 4)

- [x] 4.1 Invented place in `brief.md`, `story-plan`, the retro example and both fixtures; test that no example names the real trail

## 5. Names (fixes 5 and 6)

- [x] 5.1 `story-plan`: invented names into a new brief version
- [x] 5.2 R21 reads the character register, fails on unlisted recurring names and rare spellings
- [x] 5.3 Sentence-initial one-off look-alikes are possible variants (warnings in translations)

## 6. Workflow (fix 7)

- [x] 6.1 Legacy-book route and cast-change route in `story-workflow`
- [x] 6.2 `story_check.py status`

## 7. Brief parser (fix 8)

- [x] 7.1 `минут`, decimal minutes, `на ночь`/`сон`/`засыпать`, negations, `none (comment)`, youngest age, open answers, dated `confirmed`, "agent's choice", franchise agreement warning

## 8. Report (fix 9)

- [x] 8.1 `report --write` replaces a report for unchanged text, refuses for changed text
- [x] 8.2 Review file must name the manuscript; malformed verdicts in `review_problems`; `text_sha256`

## 9. Retro (fix 10)

- [x] 9.1 `related_books` and `related_book` signal; `version:*` events
- [x] 9.2 Audit that could not run is `ran: false`
- [x] 9.3 `retro.py check` verifies evidence and proposal files, `--book`, `new_file`
- [x] 9.4 Known patterns (likeness after renders, abandoned first attempt); privacy note on saved timelines

## 10. Cheap P3 items

- [x] 10.1 R11 short calls; R12 unsafe behaviour a child might copy
- [x] 10.2 `story-research` place identification; `story_check.py setting`
- [x] 10.3 `story-translate` version rule; `story-approve` note on `--require-approval` with translations; `story-write` takes the brief, never infers
- [x] 10.4 Audit warnings: approval over failed rules, renders before the approval, stale cast approval
- [x] 10.5 Outline `Cover` row and readable row errors

## 11. Character emotions (added during review)

- [x] 11.1 `story-artbook` expression sheet per main character (`<character>-expressions`), warning in `record --cast`
- [x] 11.2 `story-write` `Emotion:` lines in Must show and the default expression in Must not show
- [x] 11.3 Audit `emotions` section, `--require-emotions`; `story-review` image check
- [x] 11.4 `story-retro` known pattern "the same face in every scene"

## 12. Release

- [x] 12.1 Regression tests (`tests/test_story_checks.py`, `test_story.py`, `test_retro.py`, `test_distribution.py`) with synthetic fixtures
- [x] 12.2 Version 0.9.0 in both manifests, CHANGELOG, README (pins, rules count, commands)
- [x] 12.3 `openspec validate --strict`, archive the change
