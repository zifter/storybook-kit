# edition-build Specification

## Purpose

Assemble a reading edition of a scene-based book from its active manuscript and
selected illustrations, either as one self-contained HTML file or as a directory
of separate image files with a machine-readable manifest for websites.

## Requirements

### Requirement: Self-contained edition by default

Without `--external-assets`, the edition build SHALL write a single HTML file at the new `--output` path with every selected illustration embedded as a data URI, and SHALL refuse to overwrite an existing path.

#### Scenario: Default build

- **WHEN** the build runs with `--output index-v02.html` and no other flags
- **THEN** `index-v02.html` contains each illustration as `data:image/...;base64` and no relative image links

#### Scenario: Existing output

- **WHEN** `--output` names an existing file
- **THEN** the build fails and the file is unchanged

### Requirement: External-assets edition directory

With `--external-assets`, the build SHALL create the `--output` directory containing `edition.json`, `index.html` and one file per illustrated scene at `images/<SceneID>.<jpg|png|webp>`, copied byte for byte from the selected image (`.jpeg` stored as `.jpg`). No image SHALL be embedded as a data URI.

#### Scenario: Build with external assets

- **WHEN** the build runs with `--external-assets --output editions/v03` for a book with scenes S01 and S02 whose selected images are a JPEG and a PNG
- **THEN** `editions/v03/images/S01.jpg` and `editions/v03/images/S02.png` exist with the selected bytes
- **AND** `editions/v03/index.html` references them as `images/S01.jpg` and `images/S02.png`

### Requirement: Edition manifest

`edition.json` SHALL contain `schema_version` 1, the book `id`, `title`, `credit`, `html` (the relative reader path) and `scenes` in reading order. Each scene SHALL have `id`, `heading`, `alt`, `paragraphs` (plain-text strings), `image` (a path relative to the edition directory, or null) and integer `width` and `height` in pixels (null when `image` is null).

#### Scenario: Manifest matches the reader

- **WHEN** an external-assets edition is built from a manuscript whose S01 paragraph links a character card
- **THEN** `edition.json` lists S01 before S02 with the heading and alt text from the scene headings
- **AND** the S01 paragraph text has the link removed, as in `index.html`
- **AND** each `image` path resolves to an existing file whose pixel size equals `width` and `height`

### Requirement: Supported image formats and sizes

The build SHALL read pixel dimensions of JPEG, PNG and WebP illustrations without third-party libraries and SHALL fail with the scene ID when an image's format is unsupported or its dimensions cannot be read.

#### Scenario: Unreadable image header

- **WHEN** a selected illustration has a `.jpg` extension but its content has no readable frame header
- **THEN** the external-assets build fails naming the scene, and no output directory is created

### Requirement: Atomic, non-destructive output

The external-assets build SHALL fail without writing when `--output` already exists, and SHALL leave no output directory when the build fails partway.

#### Scenario: Existing output directory

- **WHEN** `--output` names an existing directory
- **THEN** the build fails and the directory contents are unchanged

### Requirement: Preview builds with missing illustrations

With `--preview`, a scene without a selected illustration SHALL be built without a figure, and in the external-assets manifest its `image`, `width` and `height` SHALL be null.

#### Scenario: Missing illustration in preview

- **WHEN** an external-assets build runs with `--preview` and S02 has no selected image
- **THEN** the S02 entry in `edition.json` has `image`, `width` and `height` set to null and the build succeeds

### Requirement: Current edition pointer

The book manifest SHALL support `artifacts.edition` pointing to the `edition.json` of the current external-assets edition, while `artifacts.preview` keeps pointing to self-contained HTML.

#### Scenario: Recording a new external edition

- **WHEN** an agent builds an external-assets edition as the current published edition
- **THEN** it sets `artifacts.edition` to `<edition directory>/edition.json` relative to the book folder and leaves `artifacts.preview` unchanged

### Requirement: Multilingual external-assets edition

When the manifest has translations, the external-assets build SHALL write into the one `--output` directory the shared `images/`, the primary `edition.json` and `index.html`, and `edition.<lang>.json` and `index.<lang>.html` per translation. Each manifest SHALL be a complete schema-version-1 edition with a `language` field, a scene SHALL reference the same image in every language, and the primary manifest SHALL list the translations.

#### Scenario: English book with a Russian translation

- **WHEN** the build runs with `--external-assets --output editions/v03` for a book with primary `en` and a `ru` translation and scenes S01 and S02
- **THEN** `editions/v03` contains `edition.json`, `edition.ru.json`, `index.html`, `index.ru.html` and `images/S01.jpg`, `images/S02.png` once
- **AND** `edition.ru.json` has `"language": "ru"`, the Russian title, credit, headings, alt text and paragraphs, and `image` paths equal to those in `edition.json`
- **AND** `edition.json` has `"translations": [{"language": "ru", "edition": "edition.ru.json"}]`

#### Scenario: Translation with different scenes

- **WHEN** the `ru` manuscript lacks scene S02
- **THEN** the build fails naming the translation and no output directory is created

#### Scenario: Single-language book

- **WHEN** the manifest has no `translations` and no `language`
- **THEN** the edition directory and `edition.json` are the same as before the change

### Requirement: Language of the self-contained edition

The default HTML build SHALL accept `--language <tag>` and build the translation with that language from its manuscript and the shared illustrations; without it the primary language is built.

#### Scenario: Build the Russian HTML edition

- **WHEN** the build runs with `--language ru --output index-ru.html`
- **THEN** the file contains the Russian text and the same embedded illustrations as the primary edition

#### Scenario: Unknown language

- **WHEN** the build runs with `--language de` for a book without a `de` translation
- **THEN** the build fails and writes nothing

### Requirement: Edition records its source

`edition.json` of an external-assets edition SHALL contain `source`: the book-relative `manuscript` path the edition was built from and the `text_sha256` of its read-aloud words, computed as `approval.py` computes it. Consumers that do not know `source` ignore it.

#### Scenario: The edition names its source

- **WHEN** an external-assets edition is built while `artifacts.manuscript` is `manuscript/v02.md`
- **THEN** `edition.json` `source.manuscript` is `manuscript/v02.md` and `source.text_sha256` equals the approval digest of that file

### Requirement: Verified illustrations at build

Every build SHALL check that each selected image is a readable PNG, JPEG or WebP and, when the render inventory names a receipt as its `attempt`, that the receipt succeeded and its result has the image's SHA-256. A build without `--preview` SHALL stop with the scene and the reason; a preview SHALL leave the image out with a note. A selection without a receipt SHALL be accepted as legacy provenance.

#### Scenario: A selection that is not its receipt's result

- **WHEN** the selected image's SHA-256 differs from its receipt's result
- **THEN** the build exits 1 naming the receipt, and `--preview` builds without that figure

### Requirement: One release check

`audit_project.py --release` SHALL require the approvals, the catalog, the scene emotions, passing image reviews with no face repeated across scenes, a verified illustration for every scene, current editions and a folder named by the project ID. `build_edition.py --release` SHALL run the same check and write nothing while it fails. The procedure SHALL be documented once and linked from the workflow, review and Studio skills.

#### Scenario: No approval

- **WHEN** `build_edition.py --release` runs on a book whose text is not approved
- **THEN** it exits 1 with the problems and no output is written

#### Scenario: Unreviewed images

- **WHEN** `build_edition.py --release` runs on a book whose selected S06 image has no review record
- **THEN** it exits 1 naming `review: S06` and no output is written

### Requirement: Aligned single-language builds

A self-contained build of a translation with `--language` SHALL stop when its scenes differ from the primary's, unless it is a `--preview`.

#### Scenario: A dropped scene

- **WHEN** the Russian text lacks S02 and `--language ru` is built without `--preview`
- **THEN** the build exits 1 naming both scene lists

### Requirement: Reader metadata in head

The default reader template SHALL wrap its metadata in `<head>` and set the edition's `lang` on `<html>` when the language is known.

#### Scenario: Default template

- **WHEN** a book without `reader.html` in English is built
- **THEN** the output starts with `<html lang="en"><head>`
