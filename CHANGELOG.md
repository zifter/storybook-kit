# Changelog

All notable changes to Storybook Kit. Versions follow [Semantic Versioning](https://semver.org/):
a new optional flag, manifest field or output field is a minor release; removing or
renaming a skill, a script under `plugins/storybook-kit/skills/*/scripts/`, a flag or an
output field is a major release. Each release is tagged `vX.Y.Z`.

## [Unreleased]

## [0.4.1] - 2026-12-17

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

[Unreleased]: https://github.com/zifter/storybook-kit/compare/v0.4.1...HEAD
[0.4.1]: https://github.com/zifter/storybook-kit/releases/tag/v0.4.1
[0.4.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.4.0
