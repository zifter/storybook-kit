## MODIFIED Requirements

### Requirement: Claude Code marketplace

The repository SHALL contain `.claude-plugin/marketplace.json` that lists the plugin `storybook-kit` with the relative source `./plugins/storybook-kit`, and `plugins/storybook-kit/.claude-plugin/plugin.json` naming the plugin `storybook-kit`. Installing it in Claude Code SHALL provide the same skills as the Codex plugin.

#### Scenario: Install from GitHub in Claude Code

- **WHEN** a user runs `/plugin marketplace add zifter/storybook-kit` and `/plugin install storybook-kit@storybook-kit`
- **THEN** the skills `story-workflow`, `story-brief`, `story-research`, `story-plan`, `story-write`, `story-approve`, `story-translate`, `story-references`, `story-artbook`, `story-render`, `story-imagegen`, `story-review`, `story-studio` and `story-retro` are available

#### Scenario: Manifests pass validation

- **WHEN** `claude plugin validate --strict` runs on the repository root and on `plugins/storybook-kit`
- **THEN** both pass
