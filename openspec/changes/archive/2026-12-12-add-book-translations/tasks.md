# Tasks

## 1. Manifest and audit

- [x] 1.1 Add a translations reader to `project_files.py` (validated entries, primary/translation manuscript scene IDs) with unit tests
- [x] 1.2 Add the `translations` section to `audit_project.py`: language tags, duplicates, title, manuscript, scene alignment, per-language character and world registers, `--require-catalog` summaries; tests for each problem and for an unchanged legacy report

## 2. Edition build

- [x] 2.1 `--external-assets` writes `edition.<lang>.json` and `index.<lang>.html` per translation with shared `images/` and `translations` in the primary manifest; tests for layout, shared image paths, mismatched scenes failing atomically, and the unchanged legacy manifest
- [x] 2.2 `--language <tag>` for the self-contained HTML build; tests for a translation and an unknown language

## 3. Documentation

- [x] 3.1 Document `translations` in `story-workflow/references/project.md` and `catalog.md`, the multilingual edition in `story-review/SKILL.md` and the README

## 4. Verification

- [x] 4.1 Run `python3 -B -m unittest discover -s tests -v` and `openspec validate add-book-translations --strict`; both pass
- [x] 4.2 Archive the change in the same PR (`openspec archive add-book-translations`) and validate `--all --strict`
