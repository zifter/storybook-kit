# Tasks

## 1. Skills

- [x] 1.1 `story-brief` SKILL.md and `references/brief.md` (fields, status, open questions; ask, never assume)
- [x] 1.2 `story-research` SKILL.md (real place facts in `references/setting-vNN.md`)
- [x] 1.3 `story-plan` SKILL.md (concepts with the owner's choice; beat sheet)
- [x] 1.4 `story-write`: draft from the beat sheet, self-review, anchoring after approval; existing rules kept
- [x] 1.5 `story-approve` SKILL.md (full text, record, gate, after approval)
- [x] 1.6 `story-translate` SKILL.md (one book, names, rhythm, length, check, approval)
- [x] 1.7 Story rules `story-write/references/story-rules.md` and `story-rules.json`, seeded with the six lessons
- [x] 1.8 `story-workflow` stage order; `project.md` paths, artifact keys and `manuscript_approval`
- [x] 1.9 Gate in `story-references`, `story-artbook` (style asked), `story-render`, `story-imagegen`
- [x] 1.10 `story-retro`: stage checklist, failure patterns with the preventing rule, franchise lesson, new signal

## 2. Scripts

- [x] 2.1 `story-write/scripts/story_text.py` (words, sentences, read-aloud pace, names, brief and outline parsers)
- [x] 2.2 `story_check.py` `brief`, `target`, `stats`, `outline`, `report` (`--write` never overwrites), `translation`
- [x] 2.3 `story-approve/scripts/approval.py` `record` and `check` (words hash, stale detection, translations)
- [x] 2.4 `audit_project.py`: `approval` section and `--require-approval`, unchanged exit code without it
- [x] 2.5 `retro.py timeline`: `renders_before_approval`

## 3. Tests and fixture

- [x] 3.1 Synthetic fixture `tests/fixtures/story/library/glim-trail` (no personal data)
- [x] 3.2 `tests/test_story.py`: brief, target, text measures, names, rules sync, report, outline, translation, approval, audit, retro signal
- [x] 3.3 Distribution test expects fourteen skills

## 4. Docs and version

- [x] 4.1 README: skills table, "Write the story", audit approval, retro patterns
- [x] 4.2 CHANGELOG `0.8.0`; both plugin manifests `0.8.0`

## 5. Verification and archive

- [x] 5.1 Unit tests on Python 3.11, `openspec validate --all --strict`, `claude plugin validate --strict`, gitleaks
- [x] 5.2 Archive the change in the same pull request

## Workflow follow-up

- After merge: tag `v0.8.0` on the merge commit and publish a GitHub release with the changelog entry.
