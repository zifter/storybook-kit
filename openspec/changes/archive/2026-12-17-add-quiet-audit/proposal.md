# Proposal

## Why

`audit_project.py` prints its full JSON report (graph, world, catalog,
translations, images) on every run. Projects that call it from their own build
scripts only need to know whether the book passed and, if not, why: ya-place's
`npm run book:import` shows the whole report on every import, which buries the
lines that matter.

## What Changes

- `audit_project.py --quiet` (short `-q`) prints one summary line,
  `audit passed: 0 problems` or `audit failed: N problem(s)`, and then one line
  per problem as `<section>: <problem>`, where the section is `graph`, `world`,
  `catalog`, `translations` or `references` (the `--require-references` gate).
- `--json` names the current behaviour explicitly: the full JSON report. It is
  the default; `--json` and `--quiet` are mutually exclusive.
- The exit code does not depend on the output mode: 0 when the audit passes,
  1 when it finds problems or cannot read the project (that message still goes
  to stderr), 2 for invalid arguments.
- Version 0.4.1, with a `CHANGELOG.md` entry; README shows `--quiet` for the
  ya-place import.

## Unchanged

- Without `--quiet`, stdout is byte-for-byte the JSON report of 0.4.0, and the
  existing flags and exit codes are the same. Libra, which runs
  `audit_project.py <book> --require-catalog` from its pinned checkout and only
  checks the exit code and echoes the output, keeps working without a change.
- Books, manifests and the other scripts are untouched.

## Impact

- Code: `plugins/storybook-kit/skills/story-review/scripts/audit_project.py`.
- Docs: `story-review/SKILL.md`, README, `CHANGELOG.md`.
- Specs: `kit-distribution` gains a requirement for the quiet audit output.
- Consumers: ya-place may add `--quiet` once it pins `v0.4.1`.
