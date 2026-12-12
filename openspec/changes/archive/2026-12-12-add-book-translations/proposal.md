# Proposal

## Why

A book is one story with one set of scenes and illustrations, but it can be
read in several languages. Today a translation has to be a separate book folder
that copies every illustration, reference and register, so a catalog such as
Libra lists the same story twice ("The Ugly Duckling" and "Гадкий утёнок") and
the two copies drift apart. One book project must be able to hold several
language versions of its text that share the same scenes and illustrations.

## What Changes

- New optional top-level `translations` list in `project.json` (still
  `schema_version` 1). The top-level `title`, `language`, `summary` and
  `artifacts.manuscript` stay the primary language. Each translation names its
  `language`, `title`, `summary`, `manuscript` and optionally `translator`,
  `source`, its own scene-anchored `characters` and `world` registers, and the
  `edition` file of the current external-assets edition in that language.
- A translation manuscript uses the same `## S01 | Heading | Alt` format and
  must contain exactly the primary manuscript's scene IDs in the same order:
  scenes and illustrations are shared, only text, headings and alt text differ.
- `build_edition.py --external-assets` writes one edition directory with the
  shared `images/`, the primary `edition.json` + `index.html`, and per
  translation `edition.<lang>.json` + `index.<lang>.html`. Every edition file
  is a complete schema-version-1 manifest pointing at the same image files.
  The primary manifest lists the translations. The self-contained HTML build
  gets `--language <tag>` to build a translation.
- `audit_project.py` reports a `translations` section: language tags valid,
  distinct and different from the primary; title present; manuscript readable
  with the same scene IDs; translation registers checked against the
  translation manuscript like the primary ones. `--require-catalog` also
  requires a valid `summary` for every translation.

What stays unchanged for existing books and consumers: a manifest without
`translations` builds and audits exactly as before (same `edition.json`, same
report apart from an empty `translations` section with status `none`), the
default HTML build is unchanged, and Storybook Studio, which ignores unknown
top-level keys, keeps reading the primary `manuscript`, `preview` and
`edition` pointers.

## Capabilities

### New Capabilities

- `book-translations`: language versions of one book in its manifest, their
  scene alignment and their audit.

### Modified Capabilities

- `edition-build`: the external-assets edition carries every language with
  shared images; the HTML build can select a language.

## Impact

- `story-review/scripts/build_edition.py`, `audit_project.py`,
  `project_files.py`; `story-review/SKILL.md`,
  `story-workflow/references/project.md`, `catalog.md`, README.
- Tests in `tests/test_edition.py` and `tests/test_workflow.py`.
- Consumer: Libra publishes all languages of a book under one book id; it pins
  the kit commit that contains this change.
