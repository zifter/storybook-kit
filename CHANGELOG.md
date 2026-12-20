# Changelog

All notable changes to Storybook Kit. Versions follow [Semantic Versioning](https://semver.org/):
a new optional flag, manifest field or output field is a minor release; removing or
renaming a skill, a script under `plugins/storybook-kit/skills/*/scripts/`, a flag or an
output field is a major release. Each release is tagged `vX.Y.Z`.

## [Unreleased]

## [0.8.0] - 2026-12-20

### Added

- A story pipeline from an idea to an approved manuscript, with five new skills:
  `story-brief` (ask and confirm the reader, occasion, read-aloud time, genre, plot
  type, real places and people, companions, franchise requests, tone, things to
  avoid, languages, names and style source; `brief/vNN.md`), `story-research`
  (facts of a real place in `references/setting-vNN.md`), `story-plan` (two or three
  concepts for the owner to choose, then a beat sheet with pages and word budget),
  `story-approve` (show the full text and record the owner's approval; illustration
  stages wait for it) and `story-translate` (translations of the same book, checked).
- Story rules `story-write/references/story-rules.md` and `story-rules.json`: 23
  checkable rules (brief match, length, sentence length, vocabulary, desire,
  obstacle, active hero, progress beats, read-aloud rhythm, dialogue, refrain,
  safety, kind resolution, calm landing, originality, original creature for a
  franchise request, public domain, real setting, scene headings, visible action,
  names, facts, scene budget).
- `story-write/scripts/story_check.py` (stdlib): `brief`, `target` (read-aloud
  minutes to words per language), `stats`, `outline`, `report` (scored rules
  checklist with word count and read-aloud minutes; `--write` records
  `checks/manuscript-vNN.json` and `.md`) and `translation` (scenes, word count,
  read-aloud ratio, names and rhythm of a translation).
- `story-approve/scripts/approval.py`: `record` writes `manuscript_approval` (path,
  SHA-256 of the read-aloud words, date) to `project.json` or a translation entry;
  `check [--primary]` exits 1 unless the texts are approved and unchanged.
- `audit_project.py`: an `approval` section in the report and `--require-approval`.
  A stale or malformed approval is a problem; a missing one is a warning when
  render receipts exist and a problem only with `--require-approval`.
- `retro.py timeline`: the signal `renders_before_approval`.
- A synthetic fixture `tests/fixtures/story/` and `tests/test_story.py`.

### Changed

- `story-workflow` runs brief, research, plan, write with self-review, approval and
  translation before any illustration stage. `story-write` drafts from the beat sheet
  and self-reviews; scene anchoring moves after approval. `story-references`,
  `story-artbook`, `story-render` and `story-imagegen` check the approval first, and
  the art book waits for the owner's style choice.
- `story-retro`'s stage checklist and known failure patterns point at the new rules
  and add the franchise-creature lesson.

### Unchanged

- Existing books stay valid: `manuscript_approval` and the new artifact keys are
  optional, `schema_version` stays 1, and the audit's exit code for a book without
  an approval is the same unless `--require-approval` is given.

## [0.7.0] - 2026-12-20

### Added

- `story-retro` skill: a retrospective of a finished or abandoned book. It finds
  process problems by stage (intake, story, references, style, characters, image
  generation, audit and build, translation), each with evidence paths, root cause and
  cost, and proposes concrete changes to named skill files without applying them.
  It writes `library/<id>/retro/<date>.md` and a summary `retro/<date>.json`.
- `story-retro/scripts/retro.py`: `timeline <book> [--notes FILE] [--no-audit]
  [--output FILE]` collects versions, style choices, render receipts and selections,
  comments, the audit and look-alike books in other languages into JSON with per-stage
  signals (read-only); `check <summary.json>` validates a summary; `aggregate <library>`
  totals retros by stage and by skill.
- A worked example and a synthetic test fixture with five lessons from earlier books.
- README section "Book retrospective".

## [0.6.0] - 2026-12-17

### Added

- Storybook Studio in `plugins/storybook-kit/studio/`: a local web app (127.0.0.1 only)
  over a library of books. Start it with
  `uv run plugins/storybook-kit/studio/studio.py --library <dir>` (default `./library`);
  dependencies are pinned in the script and `studio.py.lock`. It shows the library, each
  book's sections, text with comments and paragraph edits saved as new versions, the
  art-book board with style selection and comments, characters and the HTML editions.
- Render variants in Studio: per scene, every recorded receipt with its image, status,
  style, inputs and prompt, next to the scene spec and the selected image. Selecting a
  variant writes `selected: {image, attempt}` to the render inventory (creating
  `artbook/render-inventory.json` if the book has none), which `build_edition.py` uses;
  a comment on a variant goes to `studio/comments.json` with the receipt as `artifact`.
- Language switch in Studio's manuscript and reading views for books with
  `translations`; editing a translation saves `vNN.<lang>.md` and updates its entry.
- `story-studio` skill, so an agent can start Studio when asked to "open Studio".
- CI job running the Studio server tests on Python 3.11 with the locked dependencies.

## [0.5.0] - 2026-12-17

### Added

- `audit_project.py --quiet` (`-q`) for scripts that call the audit, such as ya-place's
  `npm run book:import`: it prints one line `audit passed: 0 problems` or
  `audit failed: N problems`, then one `<section>: <problem>` line per problem.
  `--json` names the full JSON report, which stays the default; the two are mutually
  exclusive. The exit code is the same in both modes, and without a flag the output is
  unchanged, so Libra's pinned `--require-catalog` run keeps working.

## [0.4.0] - 2026-12-17

### Added

- Claude Code plugin: `.claude-plugin/marketplace.json` and
  `plugins/storybook-kit/.claude-plugin/plugin.json`. Install with
  `/plugin marketplace add zifter/storybook-kit` and
  `/plugin install storybook-kit@storybook-kit`.
- MIT license, declared in both plugin manifests.
- `CHANGELOG.md`, release tags `vX.Y.Z` and README sections on pinning a version and
  on using the Kit from another project.
- GitHub Actions: unit tests on Python 3.11, `openspec validate --all --strict`,
  plugin manifest validation and a gitleaks secret scan.

### Changed

- Skills name their scripts as `<skill-dir>/scripts/...` (the folder holding the
  SKILL.md), so they work from a host's plugin cache with any working directory.
  Script paths, arguments and outputs are unchanged.

## [0.3.0]

Last version before release tags; pinned by commit (for example by Libra).

- Codex plugin with the seven `story-*` skills, the book format (`project.json`,
  `schema_version` 1), catalog metadata, translations, and the self-contained and
  `--external-assets` edition builds.

[Unreleased]: https://github.com/zifter/storybook-kit/compare/v0.8.0...HEAD
[0.8.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.8.0
[0.7.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.7.0
[0.6.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.6.0
[0.5.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.5.0
[0.4.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.4.0
