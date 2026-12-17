# Tasks

## 1. License and manifests

- [ ] 1.1 Add MIT `LICENSE` (copyright zifter) and `license: "MIT"` to `plugins/storybook-kit/plugin.json`; bump its version to `0.4.0`
- [ ] 1.2 Add `.claude-plugin/marketplace.json` and `plugins/storybook-kit/.claude-plugin/plugin.json`; verify with `claude plugin validate --strict` on both
- [ ] 1.3 Install the plugin from a local marketplace in a temporary Claude Code config and verify the seven skills are listed; verify the Codex marketplace still resolves the plugin

## 2. Skills

- [ ] 2.1 Write script commands in SKILL.md files as `<skill-dir>/scripts/...` and say what `<skill-dir>` is; verify a test rejects bare `python3 scripts/...` commands
- [ ] 2.2 Verify a test runs a script by absolute path from an unrelated working directory

## 3. Versioning and docs

- [ ] 3.1 Add `CHANGELOG.md` with `0.4.0`; add a test that both manifests and the top changelog entry share the version, the license is MIT and the marketplaces point at existing folders
- [ ] 3.2 README: Claude Code install, license, versions and pinning, release steps, "Use from another project" with ya-place steps; update `openspec/config.yaml` context

## 4. CI

- [ ] 4.1 Add `.github/workflows/ci.yml` (tests on Python 3.11, OpenSpec, plugin validation) and `.github/workflows/gitleaks.yml` with `.gitleaks.toml`; actions pinned by SHA, `contents: read`
- [ ] 4.2 Verify all checks pass on the pull request

## 5. Verification and archive

- [ ] 5.1 Run `python3 -B -m unittest discover -s tests -v` and `openspec validate --all --strict`; both pass
- [ ] 5.2 Archive the change in the same pull request and verify `openspec/specs/kit-distribution/spec.md` exists

## Workflow follow-up

- After merge: tag `v0.4.0` on the merge commit and publish a GitHub release with the changelog entry.
