# Design

## Context

The plugin folder `plugins/storybook-kit/` holds seven skills; four of them run
Python scripts (standard library only, Python 3.11+) that locate their sibling
modules through `__file__`, so they already run from any working directory.
The skill texts, however, show commands such as `python3 scripts/compose_prompt.py`,
which only work when the agent's working directory is the skill folder.
Codex reads `plugins/storybook-kit/plugin.json` through
`.agents/plugins/marketplace.json`. Claude Code looks for
`.claude-plugin/marketplace.json` at the repository root and, inside a plugin,
for `.claude-plugin/plugin.json`; it discovers skills from `skills/`.

Consumers today: Libra (clones the Kit at a commit from `kit.lock.json` and runs
`build_edition.py --external-assets` and `audit_project.py --require-catalog`);
ya-place (Cloudflare Worker + React PWA; agents are Claude Code via
`CLAUDE.md -> AGENTS.md` and Codex; books are TypeScript editions in
`worker/editions/*.ts` with ru/en text per page and art in
`public/_book-art/<edition>/{cover.jpg,cover.webp,<page>.webp}`).

## Goals / Non-Goals

**Goals:** install from GitHub in Claude Code and Codex; reproducible
versions for code that shells out to the scripts; checks on every PR.

**Non-Goals:** publishing to PyPI or npm (the scripts are not an importable
library API); converting images to WebP inside the Kit (stays standard-library
only); generating ya-place's TypeScript editions (ya-place's format, ya-place's
importer); changing the Codex manifest layout.

## Decisions

- **Two host manifests, one version.** Claude Code and Codex read different
  files. `plugins/storybook-kit/plugin.json` stays the source of the version;
  the Claude Code manifest repeats `name`, `version`, `description`, `author`,
  `repository` and `license`. A unit test fails when the two disagree or when
  the newest `CHANGELOG.md` entry is not that version. Alternative: omit
  `version` in the Claude manifest so Claude Code uses the commit SHA —
  rejected, every commit would look like an update and `/plugin` would show no
  version a consumer can match to a tag.
- **Marketplace entry without a version.** The Claude marketplace lists the
  plugin by relative `source` only; the version lives in the plugin manifest,
  so a bump touches two files, both checked.
- **Skill-relative script paths.** Skill texts write `<skill-dir>/scripts/x.py`
  and state once that `<skill-dir>` is the folder that holds the SKILL.md. Both
  hosts tell the agent where a skill was loaded from; the book stays wherever
  the user works. Alternative: `${CLAUDE_SKILL_DIR}` — Claude-only, Codex would
  show the literal text.
- **Script paths are a public interface.** Paths under
  `plugins/storybook-kit/skills/*/scripts/` and their arguments do not move
  without a major version; consumers pin a tag `vX.Y.Z` (or a commit) and run
  the scripts from a checkout of it. Semantic versioning: a new optional flag or
  field is minor, a removed or renamed script, flag or output field is major.
- **CI in Libra's style.** One `ci.yml` with jobs `tests` (Python 3.11, the
  minimum, through `uv`), `openspec` (`@fission-ai/openspec@2.4.0`) and
  `plugin` (`claude plugin validate --strict` from a pinned
  `@anthropic-ai/claude-code`, for the marketplace and the plugin), plus a
  separate `gitleaks.yml` with a checksum-verified gitleaks binary. Actions are
  pinned by commit SHA with the tag in a comment, checkout without persisted
  credentials, `permissions: contents: read`.

## Risks / Trade-offs

- Claude Code's manifest schema evolves → the `plugin` job pins the CLI version;
  bump it deliberately.
- `claude plugin validate` may need network or auth in CI → it validates local
  files only; if that changes, the unit test still checks the manifests' shape.
- Forgetting to tag after merge → the release steps in README and the version
  test make the missing tag visible (`git describe`).

## Migration Plan

1. Merge; tag `v0.4.0` on the merge commit and publish a GitHub release with
   the changelog entry.
2. Claude Code users: `/plugin marketplace add zifter/storybook-kit`,
   `/plugin install storybook-kit@storybook-kit`. Codex users: nothing changes.
3. Libra: optionally move `kit.lock.json` to the `v0.4.0` commit; no code change.
4. ya-place: the steps in README "Use from another project".
