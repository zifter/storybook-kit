# Tasks

## 1. Audit output

- [x] 1.1 Collect every failing reason of `audit_project.py` (section problems and the `--require-references` gate) in one list and derive the exit code from it
- [x] 1.2 Add mutually exclusive `--json` (default, full report) and `--quiet`/`-q` (summary line plus one line per problem)
- [x] 1.3 Verify the default output and exit codes match `v0.4.0` on a failing book with no flag, `--require-catalog` and `--require-references`

## 2. Tests

- [x] 2.1 Tests: quiet output for a passing book, for graph and catalog problems under `--require-catalog` (same exit code as the JSON run), for the `--require-references` gate; `--json` equals the default; `--json --quiet` is rejected

## 3. Docs and version

- [x] 3.1 Document `--quiet` and `--json` in `story-review/SKILL.md` and the README (ya-place import step)
- [x] 3.2 Bump the version to `0.5.0` in both plugin manifests; add the `0.5.0` entry to `CHANGELOG.md`

## 4. Verification and archive

- [x] 4.1 Run `python3 -B -m unittest discover -s tests -v` on Python 3.11 and `openspec validate --all --strict`; both pass
- [x] 4.2 Archive the change in the same pull request

## Workflow follow-up

- After merge: tag `v0.5.0` on the merge commit and publish a GitHub release with the changelog entry.
