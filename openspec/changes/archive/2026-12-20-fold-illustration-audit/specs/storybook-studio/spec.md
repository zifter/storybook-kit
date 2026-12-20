## ADDED Requirements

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
