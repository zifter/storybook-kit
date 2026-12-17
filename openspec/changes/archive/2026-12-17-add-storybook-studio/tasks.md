# Tasks

## 1. Move Studio

- [x] 1.1 Copy the library-based Studio modules and static files into `plugins/storybook-kit/studio/storybook_studio/` without history; leave out the database editor, imports and book content; translate the UI to English
- [x] 1.2 Add the PEP 723 launcher `studio.py` (`--library`, `--port`, `--open`, 127.0.0.1 only) and `studio.py.lock`; verify it runs on Python 3.11
- [x] 1.3 Run gitleaks and review every new file for secrets, personal data and private paths

## 2. Render variants

- [x] 2.1 List scenes in reading order with variant counts; list a scene's receipts, compositions, spec and selection
- [x] 2.2 Select a variant: write `selected: {image, attempt}` to the render inventory under the workspace lock with an optimistic check; create the inventory when missing; reject failed receipts and images that do not match their `sha256`
- [x] 2.3 Comment on a variant through `studio/comments.json`

## 3. Translations

- [x] 3.1 Language switch on the manuscript and reading views; library cards list the languages
- [x] 3.2 Paragraph edits of a translation save `vNN.<lang>.md` and update its entry

## 4. Skill, docs and version

- [x] 4.1 Add the `story-studio` skill; document the variant comment and selection format in `story-workflow/references/project.md`
- [x] 4.2 README "Storybook Studio" section (this repo and another project's library), CHANGELOG `0.6.0`, both manifests `0.6.0`, `openspec/config.yaml` context

## 5. Tests and CI

- [x] 5.1 `tests/studio/test_studio.py`: library listing, file confinement, text versions, art-book review, variants listing, selection write-back read by `build_edition.py`, receipts from `record_attempt.py`, translations, launcher
- [x] 5.2 CI job `studio` with the locked dependencies; distribution tests for the eighth skill, the pins and the job
- [x] 5.3 Run both unit test suites on Python 3.11 and `openspec validate --all --strict`

## 6. Verification and archive

- [x] 6.1 Run Studio against a copy of a real book with several attempts and a translation; screenshot the library, the variants gallery and the language switch
- [x] 6.2 Archive the change in the same pull request

## Workflow follow-up

- After merge: tag `v0.6.0` on the merge commit and publish a GitHub release with the changelog entry.
