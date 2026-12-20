# kit-distribution Specification

## Purpose

How Storybook Kit is installed in agent hosts (Codex, Claude Code), how its
scripts are located and pinned by other projects, how releases are versioned and
licensed, and which checks every change passes.

## Requirements

### Requirement: Claude Code marketplace

The repository SHALL contain `.claude-plugin/marketplace.json` that lists the plugin `storybook-kit` with the relative source `./plugins/storybook-kit`, and `plugins/storybook-kit/.claude-plugin/plugin.json` naming the plugin `storybook-kit`. Installing it in Claude Code SHALL provide the same skills as the Codex plugin.

#### Scenario: Install from GitHub in Claude Code

- **WHEN** a user runs `/plugin marketplace add zifter/storybook-kit` and `/plugin install storybook-kit@storybook-kit`
- **THEN** the skills `story-workflow`, `story-brief`, `story-research`, `story-plan`, `story-write`, `story-approve`, `story-translate`, `story-references`, `story-artbook`, `story-render`, `story-imagegen`, `story-review`, `story-studio` and `story-retro` are available

#### Scenario: Manifests pass validation

- **WHEN** `claude plugin validate --strict` runs on the repository root and on `plugins/storybook-kit`
- **THEN** both pass

### Requirement: Codex install stays unchanged

`.agents/plugins/marketplace.json` and `plugins/storybook-kit/plugin.json` SHALL keep the Codex plugin name, source path and skill folder, so the documented `codex plugin marketplace add zifter/storybook-kit` and `codex plugin add storybook-kit@storybook-kit` keep working.

#### Scenario: Existing Codex install

- **WHEN** a Codex user who installed an earlier version updates the marketplace
- **THEN** the same plugin `storybook-kit@storybook-kit` resolves to `./plugins/storybook-kit`

### Requirement: Skill scripts run from any working directory

Each skill that runs a script SHALL name it by a path relative to the skill directory, written `<skill-dir>/scripts/<name>.py` (or `<skill-dir>/../<skill>/scripts/<name>.py` for another skill's script), and SHALL say that `<skill-dir>` is the folder holding that `SKILL.md`. Scripts SHALL locate their own modules relative to their file and take the book directory as an argument.

#### Scenario: Plugin installed into a host's cache

- **WHEN** an agent in another project runs `python3 <skill-dir>/scripts/audit_project.py library/<book-id>` with its working directory at that project's root
- **THEN** the audit runs against that project's book without a Kit checkout in the working directory

### Requirement: Stable script interface for checkout consumers

The paths `plugins/storybook-kit/skills/<skill>/scripts/<script>.py`, their arguments and their output formats SHALL stay compatible within a major version. Removing or renaming a script, flag or output field SHALL require a major version bump.

#### Scenario: Libra pins a commit

- **WHEN** Libra runs `build_edition.py --external-assets` and `audit_project.py --require-catalog` from a checkout of `v0.4.0`
- **THEN** both accept the same arguments and produce the same outputs as at the previously pinned commit

### Requirement: One release version

`version` in `plugins/storybook-kit/plugin.json` SHALL be the release version. `plugins/storybook-kit/.claude-plugin/plugin.json` SHALL carry the same version, and the newest released entry in `CHANGELOG.md` SHALL be headed with it. Each release SHALL be tagged `v<version>` on the merge commit and published as a GitHub release with that changelog entry.

#### Scenario: Version mismatch

- **WHEN** the Codex manifest says `0.4.0` and the Claude Code manifest or the top changelog entry says something else
- **THEN** the unit tests fail

#### Scenario: Consumer pins a release

- **WHEN** a consumer checks out tag `v0.4.0`
- **THEN** both manifests in that checkout report version `0.4.0`

### Requirement: License

The repository SHALL contain an MIT `LICENSE` with copyright held by zifter, and both plugin manifests SHALL declare `license` `MIT`.

#### Scenario: Consumer checks the terms

- **WHEN** a consumer reads `LICENSE` or either plugin manifest
- **THEN** each states the MIT license

### Requirement: Checks on every change

GitHub Actions SHALL run on every pull request and on pushes to `main`: the unit tests on the minimum supported Python, every script entry point on Python 3.9, the Storybook Studio tests on the minimum supported Python with its locked dependencies, `openspec validate --all --strict`, plugin manifest validation and a gitleaks scan of the history and the working tree. Workflows SHALL pin third-party actions by commit SHA and grant only `contents: read`.

#### Scenario: Pull request with a failing test

- **WHEN** a pull request breaks a unit test, a Studio test, a spec, a manifest or adds a secret
- **THEN** the corresponding check fails on the pull request

#### Scenario: A script that crashes on an old Python

- **WHEN** a pull request adds a script entry point without the version check
- **THEN** the old-Python job fails

### Requirement: Quiet audit output for scripted callers

`audit_project.py` SHALL accept the mutually exclusive flags `--json` (the default: the full JSON report) and `--quiet` (short `-q`). With `--quiet` it SHALL print only a summary line with the status (`passed` or `failed`) and the problem count, then one `<section>: <problem>` line per problem. The exit code SHALL not depend on the output flag.

#### Scenario: Import script with a failing book

- **WHEN** a build script runs `audit_project.py <book> --require-catalog --quiet` on a book without a summary
- **THEN** stdout starts with `audit failed: <N> problems`, where `<N>` is the number of lines that follow, lists `catalog: missing catalog field: summary`, and the exit code is 1, the same as without `--quiet`

#### Scenario: Import script with a passing book

- **WHEN** a build script runs `audit_project.py <book> --quiet` on a book without problems
- **THEN** stdout is the single line `audit passed: 0 problems` and the exit code is 0

#### Scenario: Reference gate in quiet mode

- **WHEN** `--require-references --quiet` runs on a book whose scene shows a character state without an art-book reference
- **THEN** that state is listed as a `references:` line and the exit code is 1

#### Scenario: Libra keeps the JSON report

- **WHEN** Libra runs `audit_project.py <book> --require-catalog` without an output flag from a checkout of `v0.5.0`
- **THEN** stdout is the same JSON report as from `v0.4.0` and the exit code is the same

### Requirement: Clear failure on an old Python

Python 3.11 SHALL stay the minimum. Every script entry point and `studio/studio.py` SHALL check `sys.version_info` before any other import and, below 3.11, exit 1 with a message naming the script, the running version and interpreter, and how to run a newer one. Every script SHALL parse with Python 3.8 syntax so the check is reached.

#### Scenario: Default macOS python3

- **WHEN** `python3 audit_project.py <book>` runs on Python 3.9
- **THEN** it exits 1 with `audit_project.py: Storybook Kit needs Python 3.11 or newer; this is Python 3.9...` and no traceback

### Requirement: Python version in the docs

The README and every skill that runs a script SHALL say that the scripts need Python 3.11 or newer and how to check it.

#### Scenario: Reading a skill

- **WHEN** an agent reads a skill that runs a script
- **THEN** it learns that the script needs Python 3.11 or newer (`python3 --version`)

### Requirement: Drift tests

CI SHALL fail when the story rules table and `story-rules.json` differ in order, ID, key, check, severity, condition or title, when a document names a rule ID that does not exist, when the documented paces or age bands differ from the code, when the brief format lists other fields than the check reads, or when the README's skill table differs from the plugin's skills.

#### Scenario: A rule edited in one place

- **WHEN** a pull request changes a rule's severity in the JSON only
- **THEN** the unit tests fail

### Requirement: Studio image dependency

Studio's pinned dependencies SHALL include Pillow for image previews, locked in `studio.py.lock`, and the CI Studio job SHALL install them from the lock.

#### Scenario: Locked Pillow

- **WHEN** the distribution tests read the Studio header and the lock
- **THEN** every pinned dependency, Pillow included, is in the lock at the same version
