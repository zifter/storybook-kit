## MODIFIED Requirements

### Requirement: Checks on every change

GitHub Actions SHALL run on every pull request and on pushes to `main`: the unit tests on the minimum supported Python, every script entry point on Python 3.9, the Storybook Studio tests on the minimum supported Python with its locked dependencies, `openspec validate --all --strict`, plugin manifest validation and a gitleaks scan of the history and the working tree. Workflows SHALL pin third-party actions by commit SHA and grant only `contents: read`.

#### Scenario: Pull request with a failing test

- **WHEN** a pull request breaks a unit test, a Studio test, a spec, a manifest or adds a secret
- **THEN** the corresponding check fails on the pull request

#### Scenario: A script that crashes on an old Python

- **WHEN** a pull request adds a script entry point without the version check
- **THEN** the old-Python job fails

## ADDED Requirements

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
