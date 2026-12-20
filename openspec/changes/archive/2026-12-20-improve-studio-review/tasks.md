# Tasks

## 1. Versions and labels

- [x] 1.1 `versions.py`: versions per language, manuscript and edition scenes as read aloud (cached), freshness, built version, word diff
- [x] 1.2 "Current manuscript" and "Built edition" banners with approval, source and "N scenes differ"
- [x] 1.3 `build_edition.py --external-assets` writes `source` to `edition.json`
- [x] 1.4 Versions page with markers and comparison; earlier versions read-only; editor names the new version and the approval consequence

## 2. Overview

- [x] 2.1 `kit.py` imports `story_text`, `approval`, `story_check` and runs `audit_project.py` (ordinary and `--require-approval`)
- [x] 2.2 Overview with stage, brief, approvals and self-check per language, requested languages, freshness, cast approval, sheets, style and audit; `/api/review`, `/api/audit`; loading, error and retry
- [x] 2.3 Library cards: "Edition available" or "No edition yet", next step, every language

## 3. Broken views

- [x] 3.1 Standalone built edition through Studio; language links stay in Studio; raw HTML may load same-origin images
- [x] 3.2 Receipt page per attempt; every generated link opens
- [x] 3.3 Contact sheet: whole-sheet image, selected scenes in reading order, distinct empty and error states

## 4. Review flow

- [x] 4.1 Scene page: sticky spec, attempt strip, A/B comparison, previous/next, failure counts, selection without receipt
- [x] 4.2 Drafts kept per target, statuses beside their controls, Retry, specific labels
- [x] 4.3 Sticky language and scene
- [x] 4.4 Cast page with line-up, sheets, expression sheets, approval per card and earlier notes; art-book links to it
- [x] 4.5 Names in the tree, HTML error pages, skip link, focus and field contrast, no duplicate edition title

## 5. Docs, tests and version

- [x] 5.1 README Studio section, `story-studio` and `story-review` skills, CHANGELOG 0.10.0, both manifests and README pins 0.10.0
- [x] 5.2 `tests/studio/fixture_library.py` and `tests/studio/test_review.py` (every new endpoint, every generated link); `test_edition.py` for `source`
- [x] 5.3 Run both suites on Python 3.11, `openspec validate --all --strict`; check Studio on the fixtures and privately on a real book copy; before/after screenshots of fixtures only
