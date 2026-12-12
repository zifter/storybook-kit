# Proposal

## Why

`build_edition.py` writes one self-contained HTML file with every illustration
embedded as base64. That is ideal for offline reading and Studio, but a website
such as Libra cannot lazy-load, resize or thumbnail embedded images, and has to
parse HTML to recover scene order and text. Libra needs the same edition as
separate image files plus a machine-readable description, built by the Kit so
the site does not duplicate the assembly rules.

## What Changes

- New `--external-assets` mode for `build_edition.py`: `--output` names a new
  directory that receives `edition.json`, `index.html` and
  `images/<SceneID>.<jpg|png|webp>`.
- `edition.json` (schema version 1) lists the book `id`, `title`, `credit` and
  the scenes in reading order with `heading`, `alt`, `paragraphs`, the relative
  `image` path (or `null`), and the image `width` and `height` in pixels.
- `index.html` is the same reader as the default edition, with relative image
  links, intrinsic sizes and lazy loading.
- The edition is written atomically and never replaces an existing path.
- New manifest pointer `artifacts.edition` for the current external edition's
  `edition.json`.

What stays unchanged: without the flag the script writes the same
self-contained HTML as today, `--output` keeps refusing existing files, and
`artifacts.preview` keeps pointing to self-contained HTML.

## Capabilities

### New Capabilities

- `edition-build`: assembling a reading edition from the active manuscript and
  selected images, in the self-contained and the external-assets forms, and the
  edition manifest consumed by websites.

### Modified Capabilities

(none)

## Impact

- `plugins/storybook-kit/skills/story-review/scripts/build_edition.py`,
  `story-review/SKILL.md`, `story-workflow/references/project.md`, README.
- `tests/test_workflow.py`.
- Consumers: Libra reads `edition.json` and the image files; no new
  dependencies (image sizes are read from file headers with the standard library).
