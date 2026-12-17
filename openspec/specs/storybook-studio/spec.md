# storybook-studio Specification

## Purpose

Storybook Studio is the Kit's local web app for looking at and reviewing the books of a
library: how it is launched against any project's library, what it shows, and which
files it writes back, always in the Kit's own formats (comments, text versions, art-book
reviews and render-variant selections in the render inventory).

## Requirements

### Requirement: Launch against any library

The Kit SHALL ship Storybook Studio at `plugins/storybook-kit/studio/studio.py`, runnable with `uv run` on Python 3.11 or newer. It SHALL take `--library <dir>` (default `./library` relative to the working directory) and `--port` (default 8780), SHALL listen on 127.0.0.1 only, and SHALL exit with an error when the library folder does not exist. Its third-party dependencies SHALL be pinned to exact versions in the script's inline metadata and locked in `studio.py.lock`.

#### Scenario: Open another project's library

- **WHEN** a user runs `uv run <kit>/plugins/storybook-kit/studio/studio.py --library /path/to/project/content/library`
- **THEN** Studio serves `http://127.0.0.1:8780/` listing the books of that folder

#### Scenario: Missing library

- **WHEN** the `--library` folder does not exist
- **THEN** the launcher exits with status 1 and names the folder

### Requirement: Library and book workspace

Studio SHALL list every subfolder of the library that has a `project.json`, show manifests it cannot read under a separate heading, and open each book in a workspace with a section tree for the brief, manuscript, characters, art book, references, render variants and editions it has. It SHALL serve only files inside the book folder that the manifest or a book page links to.

#### Scenario: A path outside the book

- **WHEN** a manifest points an artifact at `../other/story.md` or at a symlink leaving the book
- **THEN** Studio refuses to serve it

### Requirement: Review written back in the Kit's formats

Studio SHALL save comments to `studio/comments.json`, paragraph edits as a new version file next to the edited file with the manifest pointer moved to it, and art-book style choices and card comments to `artbook/reviews/<board-version>.json`. Each write SHALL be atomic and SHALL refuse a stale revision with HTTP 409.

#### Scenario: Edit a manuscript paragraph

- **WHEN** the user edits one paragraph of `manuscript/v01.md`
- **THEN** Studio writes `manuscript/v02.md`, points `artifacts.manuscript` at it and keeps `v01.md`

### Requirement: Render variants per scene

For each scene, in `scene_order`, then manuscript heading order, then any other scene found, Studio SHALL show the latest `scenes/<ID>/spec-vNN.md`, the image selected in the render inventory, and every receipt in `renders/<id>/attempts/vNN.json` with its status, image, style, inputs and prompt, plus compositions in `scenes/<ID>/attempts/` that no receipt used. A variant comment SHALL be saved to `studio/comments.json` with the receipt path as `artifact` and the scene ID as `scene`.

#### Scenario: Several attempts of one scene

- **WHEN** scene S07 has receipts v01 to v04, two succeeded, one failed
- **THEN** its page shows four variants, the failed one without an image and with its error

### Requirement: Select a variant for the next build

Selecting a variant SHALL set the scene asset's `selected` in the render inventory to `{"image": <the receipt's result path>, "attempt": <the receipt path>}` and keep every other asset and attempt. When the book has no inventory, Studio SHALL create `artbook/render-inventory.json` and `artifacts.render_inventory`.

#### Scenario: The next edition uses the selection

- **WHEN** the user selects receipt `renders/s01/attempts/v02.json` of S01
- **THEN** `build_edition.py` reads that receipt's image as the S01 illustration

### Requirement: Only verified variants can be selected

Studio SHALL refuse to select a receipt that did not succeed, belongs to another scene, or whose stored image does not match its `sha256`, and SHALL answer 409 when the selection changed since the page loaded.

#### Scenario: A failed attempt

- **WHEN** the user tries to select a receipt with status `failed`
- **THEN** Studio refuses and the inventory is unchanged

### Requirement: Read every language of a book

For a book with `translations`, Studio SHALL offer a language switch on the manuscript view and on the reading view, listing the primary language and each translation that has content for that view; the reading view of a translation SHALL use the HTML named by its `edition.<lang>.json`. Editing a translation paragraph SHALL save `vNN.<lang>.<ext>` and update that translation's `manuscript`. A book without `translations` SHALL show no switch.

#### Scenario: Switch the reading view to Russian

- **WHEN** a book lists a translation `ru` with `edition` `editions/v03/edition.ru.json`
- **THEN** the reading view links to `?lang=ru`, which shows `index.ru.html` of that edition

### Requirement: Agents can start Studio

The plugin SHALL include a `story-studio` skill that gives the launch command relative to the skill directory, the address to give the user, and the files Studio writes back.

#### Scenario: Open Studio

- **WHEN** a user asks an agent with the plugin installed to open Studio
- **THEN** the agent starts `studio.py` for the project's library and reports `http://127.0.0.1:8780/`
