## MODIFIED Requirements

### Requirement: Library and book workspace

Studio SHALL list every subfolder of the library that has a `project.json`, show manifests it cannot read under a separate heading, and open each book in a workspace with a section tree for the brief, current manuscript, versions, cast, art book, references, render variants, built edition and contact sheet it has. It SHALL serve only files inside the book folder that the manifest or a book page links to.

#### Scenario: A path outside the book

- **WHEN** a manifest points an artifact at `../other/story.md` or at a symlink leaving the book
- **THEN** Studio refuses to serve it

## ADDED Requirements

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
