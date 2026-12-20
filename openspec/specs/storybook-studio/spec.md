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

Studio SHALL list every subfolder of the library that has a `project.json`, show manifests it cannot read under a separate heading, and open each book in a workspace with a section tree for the brief, current manuscript, versions, cast, art book, references, render variants, built edition and contact sheet it has. It SHALL serve only files inside the book folder that the manifest or a book page links to.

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

### Requirement: Library cards state the edition and the next step

A library card SHALL say "Edition available" or "No edition yet", the next step from `story_check.py status` and every language of the book. Studio SHALL NOT call a book ready because an export exists.

#### Scenario: A draft without an edition

- **WHEN** a book has a manuscript and no preview or edition
- **THEN** its card says "No edition yet" and names the next step

### Requirement: Readable error pages

A failed page request from a browser SHALL get an HTML page that names the problem and links back to the book or the library. API and workspace requests SHALL keep JSON errors.

#### Scenario: An unknown language in a page URL

- **WHEN** a browser opens `/storybook/<book>/files/manuscript?lang=de` for a book without German
- **THEN** Studio answers 404 with an HTML page naming the problem and linking back to the book

### Requirement: Current manuscript and built edition are labelled

The manuscript view SHALL be labelled "Current manuscript" with its language, file and owner-approval status. The reading view SHALL be labelled "Built edition" with its language, file, file date and the manuscript it was built from: `edition.json` `source`, else the newest manuscript version with the same words, else "source unknown".

#### Scenario: Labels on both views

- **WHEN** the user opens the English manuscript and then the English built edition
- **THEN** the first says "Current manuscript · English (en)" with its file and the second "Built edition · English (en)" with the manuscript it was built from

### Requirement: Differences between the current text and the built edition are flagged

Studio SHALL compare the current manuscript and the built edition scene by scene as read aloud, ignoring link syntax, emphasis, comments and line wrapping. When they differ, the manuscript, reading and overview views SHALL show how many scenes differ and link to each scene's comparison; when Studio cannot compare, it SHALL say "Source unknown".

#### Scenario: The edition tells an older story

- **WHEN** the built edition was made from `manuscript/v02.md` and the current manuscript `v03.md` changes S01 and S03
- **THEN** the manuscript and reading views both say "2 scenes differ" and link to S01 and S03 in the comparison

### Requirement: Book overview with decisions and evidence

The book overview SHALL show the stages from `story_check.py status`, the brief, the text approval and self-check per language from `approval.py`, each edition's freshness, the cast approval and sheets, and the chosen style, each linked to its artifact, with unknown, missing, stale and invalid shown differently. Its actions SHALL be "Review current text" and "Read built edition"; `/storybook/<book>/api/review` returns the same data.

#### Scenario: Approvals are missing for the current text

- **WHEN** the owner approved `manuscript/v02.md`, the current English text is `v03.md` and the Russian translation has no approval
- **THEN** the overview shows English "Approval is stale" and Russian "Current text approval missing"

### Requirement: Overview runs the audit and the publishing check

The overview SHALL show the results of `audit_project.py --quiet` and `audit_project.py --quiet --require-approval` with the time they ran, while loading, when they fail to run and with a way to retry. They SHALL be available as JSON at `/storybook/<book>/api/audit`.

#### Scenario: Publishing is blocked

- **WHEN** the Russian translation has no approval
- **THEN** the project audit and the publishing check are shown separately and the publishing check names the Russian text

### Requirement: Studio only reports approvals

Studio SHALL NOT write, infer or carry forward `manuscript_approval` or `cast_approval`; for a missing or stale approval it SHALL name the skill and command the agent uses after the owner answers.

#### Scenario: Approval missing

- **WHEN** a text approval is missing
- **THEN** the overview points to `approval.py record` in story-approve and `project.json` is unchanged

### Requirement: Standalone built edition

Studio SHALL offer the built edition outside its layout at `/storybook/<book>/view/preview/standalone[?lang=]`, rendered by the sanitising edition renderer with every local image resolved through Studio and served without scripts (`default-src 'none'; img-src 'self' data:`). Links from one language's edition to another SHALL open that language in Studio. Raw HTML files SHALL stay sandboxed without scripts and MAY load images from the same Studio origin.

#### Scenario: External-assets edition opened separately

- **WHEN** the user opens a built edition with separate image files separately
- **THEN** every image loads and the page declares the edition's language

### Requirement: Receipt detail view

Every render attempt SHALL have a read-only page at `/storybook/<book>/scenes/<S>/attempts/<vNN>` showing its status, times, generator, style, error, inputs, the checks it names, its image and the full receipt, with a link back to the attempt card. Every receipt link Studio generates SHALL open; JSON files SHALL stay unavailable through the materials route.

#### Scenario: A failed attempt

- **WHEN** the user follows the receipt link of a failed attempt
- **THEN** Studio shows its status and error instead of a 404

### Requirement: Contact sheet display

The contact sheet view SHALL show the selected scene images of the render inventory in reading order with links to each scene, and the sheet file itself: one figure per scene, or a single image outside any figure as the whole sheet. It SHALL distinguish "no selections", "cannot parse this sheet" and "image unavailable".

#### Scenario: A sheet saved as one image

- **WHEN** the contact sheet HTML is a single `<img src="contact-sheet.jpg">`
- **THEN** Studio shows that image and the selected scenes, not an empty state

### Requirement: Compare render attempts with the spec in view

A scene's page SHALL keep the scene spec in view next to a strip of every attempt (status, selected marker) and two equal-size images, the selected baseline first by default and any two attempts by `?a=<vNN>&b=<vNN>`, with links to the previous and next scene in reading order. Scene counts SHALL separate images from failed attempts. A selected image without a matching receipt SHALL be named as such and stay selected until the owner chooses another attempt.

#### Scenario: Five attempts

- **WHEN** a scene has five attempts and the second is selected
- **THEN** all five are in the strip above the fold and the selected one is shown beside another attempt at the same size

### Requirement: Versions and changes per language

Studio SHALL list the numbered manuscript versions of each language with current, approved and built markers and file dates, open earlier versions read-only with an "Earlier version" label, and compare any two versions, or a version and the built edition, scene by scene with changed words marked, stacked on narrow screens. The paragraph editor SHALL name the version it will write and say when saving leaves the text without an owner approval.

#### Scenario: Compare the built edition with the current text

- **WHEN** the user opens `/storybook/<book>/versions?from=edition`
- **THEN** Studio lists each differing scene with the removed and added words, and the unchanged scenes

### Requirement: Safe drafts and clear feedback

Studio SHALL keep an unsaved comment in the browser per book and target until it is saved, clear a validation message once the text is corrected, show each status next to the control it belongs to, keep the text when saving fails and offer Retry when comments cannot be loaded. Variant controls SHALL name the scene and attempt ("Select S01 v02 for the next build") and say that editions already built stay unchanged.

#### Scenario: Navigating away from a typed comment

- **WHEN** the user types a variant comment, opens another scene and comes back
- **THEN** the typed text is still in the field

### Requirement: Language and scene carry over

Views that exist per language (overview, current manuscript, built edition, versions) SHALL keep the chosen language in their links and Studio SHALL remember it per book for links from other views. Switching the language or moving between the manuscript and the built edition SHALL keep the scene in view. The primary manuscript SHALL declare the book's primary language.

#### Scenario: From the English manuscript to the edition

- **WHEN** the user reads S07 of the English manuscript and opens the built edition
- **THEN** the English edition opens at S07

### Requirement: Cast with sheets and line-up

Studio SHALL show the cast on one page: the height line-up first (board card `lineup`, `cast-lineup` or `height-lineup`, or legacy `family-height` or `scale`), then per character its turnaround sheet, its expression sheet (`<character>-expressions`) and its states, where a state's image and name are one link. Each sheet SHALL show whether `cast_approval` covers its current image and the review comments from earlier board versions. Art-book cards of the cast SHALL link to it.

#### Scenario: A new expression sheet

- **WHEN** the cast was approved before `mira-expressions` was added to the board
- **THEN** the cast page shows the approval as stale and that sheet as "Not in the cast approval"

### Requirement: One edition family across languages

When a book has an external-assets edition (`artifacts.edition`), Studio SHALL read every language's built edition from it; a separate `artifacts.preview` SHALL be shown only as a *Draft preview* at `?draft=1`, labelled as not the built edition. A book with only a preview SHALL read it as before.

#### Scenario: An older preview beside a new edition

- **WHEN** a book has both `preview` and `edition`
- **THEN** the English built edition is the edition's `index.html` and links to the draft

### Requirement: Studio uses the Kit's board and register schema

Studio SHALL validate the art-book board and the character register with the Kit's shared schema before rendering them, show `place` and `prop` cards in their own sections, and accept states without a description.

#### Scenario: Prop cards

- **WHEN** the board has a `prop` card
- **THEN** the art book shows a Props section

### Requirement: Editing brief fields and renewal notes

Studio SHALL offer the paragraph editor on list-item fields of a Markdown text (such as `- **Tone:** ...`), and the editor SHALL list what a saved change makes out of date (the brief's confirmation, the self-check, the owner's approval, translations, the built edition). The title editor SHALL say it changes the catalog title.

#### Scenario: Edit the brief's tone

- **WHEN** the user saves a new Tone line
- **THEN** Studio writes `brief/v02.md` with it, moves the pointer, and names the brief's confirmation as needing renewal

### Requirement: Sized image previews

Studio SHALL serve resized previews of book images at fixed widths, made with Pillow and cached outside the book folder, with a version in the URL; each preview SHALL link to its original. Without Pillow, or for an image already that small, it SHALL serve the original.

#### Scenario: A wide image

- **WHEN** a 900-pixel image is requested at width 320
- **THEN** Studio answers with a 320-pixel JPEG and the book folder is unchanged

### Requirement: Screen-reader basics

Every Studio page SHALL have a language, one main landmark, a level-one heading, unique IDs, text alternatives on images, labels on form controls and accessible names on links and buttons, and only the library page SHALL mark the Library link as the current page.

#### Scenario: Crawl the fixture library

- **WHEN** the tests follow every Studio link in the fixture library
- **THEN** no page breaks these rules
