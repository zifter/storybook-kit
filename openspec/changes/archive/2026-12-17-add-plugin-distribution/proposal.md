# Proposal

## Why

Storybook Kit installs only as a Codex plugin, has no license, no release
history and no CI. Other projects cannot plug it in with confidence: the
owner's ya-place app (a Claude Code and Codex repository with its own
illustrated-book reader) needs to install the skills in Claude Code, call the
build and audit scripts from its own code at a known version, and know the
terms under which it may do so. Libra already pins a Kit commit and runs the
scripts from a checkout, but nothing checks on each change that the scripts,
the specs and the manifests still work.

## What Changes

- MIT `LICENSE` (copyright zifter) and `license: "MIT"` in the plugin manifests.
- A Claude Code marketplace at `.claude-plugin/marketplace.json` and a Claude
  Code manifest at `plugins/storybook-kit/.claude-plugin/plugin.json`, so
  `/plugin marketplace add zifter/storybook-kit` and
  `/plugin install storybook-kit@storybook-kit` install the same seven skills.
- Skills name their scripts relative to the skill directory (`<skill-dir>/scripts/...`)
  and never assume the working directory is a Kit checkout.
- One release version, `version` in `plugins/storybook-kit/plugin.json`,
  bumped to `0.4.0`; the Claude Code manifest repeats it and a test keeps the
  two and the top `CHANGELOG.md` entry equal. Releases are tagged `vX.Y.Z`.
- `CHANGELOG.md` and README sections on pinning a version and on using the Kit
  from another project, with the exact steps for ya-place.
- GitHub Actions on pull requests and pushes to `main`: unit tests,
  `openspec validate --all --strict`, plugin manifest validation and a
  gitleaks secret scan; actions pinned by SHA, `permissions: contents: read`.

What stays unchanged: the Codex marketplace (`.agents/plugins/marketplace.json`)
and the Codex install commands; the skill names; every script path under
`plugins/storybook-kit/skills/` and the script command lines, inputs and
outputs, so Libra's pinned commit and future pins keep calling
`build_edition.py` and `audit_project.py` the same way; the book format
(`schema_version` 1). No script behaviour changes.

## Capabilities

### New Capabilities

- `kit-distribution`: how hosts install the Kit, how scripts are located, how
  versions and releases are identified, the license, and the checks every
  change passes.

### Modified Capabilities

(none)

## Impact

- New: `LICENSE`, `CHANGELOG.md`, `.claude-plugin/marketplace.json`,
  `plugins/storybook-kit/.claude-plugin/plugin.json`, `.github/workflows/ci.yml`,
  `.github/workflows/gitleaks.yml`, `.gitleaks.toml`, `tests/test_distribution.py`.
- Changed: `plugins/storybook-kit/plugin.json` (version, license),
  SKILL.md files of the skills that run scripts, `README.md`, `openspec/config.yaml`.
- Consumers: Libra keeps working unchanged and may pin `v0.4.0` instead of a
  bare commit. ya-place needs changes on its own side (install settings, an
  import script, a version lock); they are listed in the README and made in
  ya-place, not here.
