# Tasks

## 1. Skill

- [x] 1.1 Add `plugins/storybook-kit/skills/story-retro/SKILL.md` (inputs, evidence, stages, proposals, report; proposes only)
- [x] 1.2 Add `references/retro-format.md`: stage checklist, known failure patterns, report and summary JSON formats
- [x] 1.3 Add the worked example `references/example/2026-12-20.{md,json}` for the fixture

## 2. Script

- [x] 2.1 `retro.py timeline`: versions, styles, receipts and selection, comments by stage, events, audit, sibling books, signals; read-only; `--notes`, `--no-audit`, `--output` (never overwrites)
- [x] 2.2 `retro.py check`: validate a summary JSON
- [x] 2.3 `retro.py aggregate`: totals by stage and skill, invalid summaries listed

## 3. Tests and fixture

- [x] 3.1 Synthetic fixture `tests/fixtures/retro/` reproducing the five lessons, no personal data
- [x] 3.2 `tests/test_retro.py`: each lesson's signal, details, read-only and no overwrite, translations entry is not a split, errors, example valid and grounded in the fixture, check problems, aggregate
- [x] 3.3 Distribution test expects the ninth skill

## 4. Docs and version

- [x] 4.1 README: skills table, "Book retrospective" section (when and how to run it)
- [x] 4.2 CHANGELOG `0.7.0`; both plugin manifests `0.7.0`

## 5. Verification and archive

- [x] 5.1 Unit tests on Python 3.11, `openspec validate --all --strict`, `claude plugin validate --strict`, gitleaks
- [x] 5.2 Archive the change in the same pull request

## Workflow follow-up

- After merge: tag `v0.7.0` on the merge commit and publish a GitHub release with the changelog entry.
