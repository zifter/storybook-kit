# Proposal

## Why

Libra (libra.zifter.dev) will publish finished books from a library and needs to
list them by genre, reader age and language with a short blurb. Today
`project.json` only has `id`, `title` and `artifacts`; reader and language live
as free text in `story.md`, which no consumer can parse. Each publisher would
have to invent its own metadata and keep it in sync by hand.

## What Changes

- Four optional top-level fields in `project.json`: `genre` (an ID from a closed
  vocabulary shipped with the Kit), `age` (`"N+"` or `"N-M"`), `language`
  (a BCP 47 tag) and `summary` (one to three sentences).
- `artifacts.cover` is documented as a raster image (`.jpg`, `.png`, `.webp`)
  that catalogs can show and thumbnail.
- The genre vocabulary is documented in `story-workflow/references/catalog.md`
  and stored machine-readably in `story-workflow/references/genres.json`.
- `story-workflow` fills the fields when it creates a book and keeps
  `summary` current as the manuscript changes.
- `audit_project.py` validates the fields that are present and reports a
  `catalog` section; a new `--require-catalog` flag fails unless all four
  fields and a cover are present and valid.

What stays unchanged: `schema_version` stays `1`; books without the new fields
remain valid and audit exactly as before (the audit only fails on fields that
are present and malformed, or with `--require-catalog`). Other scripts keep
ignoring unknown top-level keys.

## Capabilities

### New Capabilities

- `catalog-metadata`: catalog fields in the book manifest, their formats, the
  genre vocabulary, and how the audit validates them.

### Modified Capabilities

(none)

## Impact

- `plugins/storybook-kit/skills/story-workflow/SKILL.md`, `references/project.md`,
  new `references/catalog.md` and `references/genres.json`.
- `plugins/storybook-kit/skills/story-review/scripts/audit_project.py` and
  `story-review/SKILL.md`.
- `tests/test_workflow.py`.
- Consumers: Libra reads the fields; Storybook Studio's handling of unknown
  top-level keys is unverified (its source is not in this repository).
