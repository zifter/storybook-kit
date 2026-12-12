# Tasks

## 1. Build mode

- [x] 1.1 Read pixel sizes from JPEG, PNG and WebP headers with the standard library and verify unit tests for each format and for an unreadable header
- [x] 1.2 Refactor `build_edition.py` so one parse feeds both forms, keep the default output identical, and verify the existing build test still passes unchanged
- [x] 1.3 Add `--external-assets`: write `images/`, `index.html` and `edition.json` into a temporary sibling directory and rename it into place; verify tests for the directory layout, manifest fields, relative links, `.jpeg` → `.jpg`, existing output refusal, failed build leaving no directory, and `--preview` nulls

## 2. Documentation

- [x] 2.1 Document the mode, `edition.json` fields and `artifacts.edition` in `story-review/SKILL.md`, `story-workflow/references/project.md` and the README, and verify the documented command runs in a test fixture

## 3. Verification

- [x] 3.1 Run `python3 -B -m unittest discover -s tests -v` and `openspec validate add-external-assets-edition --strict`; both pass

## Workflow follow-up

- Archive the change with `openspec archive add-external-assets-edition` after the PR is merged, and verify `openspec/specs/edition-build/spec.md` exists.
