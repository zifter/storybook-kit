# Proposal

## Why

Storybook Studio, the local app the owner uses to look at and review Kit books, lives
outside this repository as a separate app. It reads the Kit's book format, so every
format change has to be mirrored there, and other projects (for example ya-place) cannot
open their own library in it. Studio is part of the Kit: the visualisation and
debugging tool for the book-making process. Two things are missing in it today: there
is no way to see every render attempt of a scene and pick one, so selections are made
by hand-editing the render inventory, and books with `translations` (0.4.0) show only
the primary language.

## What Changes

- Move the library-based Studio into `plugins/storybook-kit/studio/`: library list,
  book workspace with a section tree, manuscript/brief/references/guidelines pages with
  paragraph edits saved as new versions, comments in `studio/comments.json`, the
  art-book board with style selection and comments in `artbook/reviews/<version>.json`,
  characters and the HTML edition views. The UI is in English. The older database-backed
  editor and any book content are not brought over.
- A launcher `uv run plugins/storybook-kit/studio/studio.py [--library <dir>] [--port N]
  [--open]`, default library `./library`, bound to 127.0.0.1 only, no authentication;
  dependencies pinned in its PEP 723 header and locked in `studio.py.lock`.
- A `story-studio` skill that tells an agent how to start Studio for the current
  project and what Studio writes back.
- Render variants: per scene, the scene spec and selected image next to every receipt
  under `renders/<job>/attempts/`, with status, style, inputs, prompt and composition
  folder. Selecting a variant writes the scene's `selected` in the render inventory, the
  pointer `build_edition.py`, `contact_sheet.py` and `style_status.py` read. Variant
  comments are scene comments in `studio/comments.json` with the receipt as `artifact`.
- A language switch on the manuscript and reading views for books with `translations`;
  editing a translation saves `vNN.<lang>.md` and updates that translation's entry.
- Studio server tests in `tests/studio/` and a CI job that runs them on Python 3.11 with
  the locked dependencies. Version `0.6.0`.

What stays unchanged: the book format (`schema_version` 1) and every existing file
format; the skill scripts, their paths, flags and outputs; the other seven skills; the
stdlib-only unit test job. Studio writes only files and fields the Kit already defines
(plus creating the render inventory the Kit documents when a book has none). Books that
were never opened in Studio are untouched; Libra and ya-place keep working as before.

## Capabilities

### New Capabilities

- `storybook-studio`: the local Studio app: launch, library and book views, the files it
  writes back, render variants and selection, and translations.

### Modified Capabilities

- `kit-distribution`: the plugin ships an eighth skill, `story-studio`, and CI also runs
  the Studio tests.

## Impact

- New: `plugins/storybook-kit/studio/` (launcher, lock, `storybook_studio` package),
  `plugins/storybook-kit/skills/story-studio/SKILL.md`, `tests/studio/test_studio.py`.
- Changed: `.github/workflows/ci.yml`, `tests/test_distribution.py`, `README.md`,
  `CHANGELOG.md`, both plugin manifests (`0.6.0`), `openspec/config.yaml`,
  `story-workflow/references/project.md`.
