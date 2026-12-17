## MODIFIED Requirements

### Requirement: Claude Code marketplace

The repository SHALL contain `.claude-plugin/marketplace.json` that lists the plugin `storybook-kit` with the relative source `./plugins/storybook-kit`, and `plugins/storybook-kit/.claude-plugin/plugin.json` naming the plugin `storybook-kit`. Installing it in Claude Code SHALL provide the same skills as the Codex plugin.

#### Scenario: Install from GitHub in Claude Code

- **WHEN** a user runs `/plugin marketplace add zifter/storybook-kit` and `/plugin install storybook-kit@storybook-kit`
- **THEN** the skills `story-workflow`, `story-write`, `story-references`, `story-artbook`, `story-render`, `story-imagegen`, `story-review` and `story-studio` are available

#### Scenario: Manifests pass validation

- **WHEN** `claude plugin validate --strict` runs on the repository root and on `plugins/storybook-kit`
- **THEN** both pass

### Requirement: Checks on every change

GitHub Actions SHALL run on every pull request and on pushes to `main`: the unit tests on the minimum supported Python, the Storybook Studio tests on the minimum supported Python with its locked dependencies, `openspec validate --all --strict`, plugin manifest validation and a gitleaks scan of the history and the working tree. Workflows SHALL pin third-party actions by commit SHA and grant only `contents: read`.

#### Scenario: Pull request with a failing test

- **WHEN** a pull request breaks a unit test, a Studio test, a spec, a manifest or adds a secret
- **THEN** the corresponding check fails on the pull request
