## ADDED Requirements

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
