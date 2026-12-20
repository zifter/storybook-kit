## ADDED Requirements

### Requirement: Verified illustrations at build

Every build SHALL check that each selected image is a readable PNG, JPEG or WebP and, when the render inventory names a receipt as its `attempt`, that the receipt succeeded and its result has the image's SHA-256. A build without `--preview` SHALL stop with the scene and the reason; a preview SHALL leave the image out with a note. A selection without a receipt SHALL be accepted as legacy provenance.

#### Scenario: A selection that is not its receipt's result

- **WHEN** the selected image's SHA-256 differs from its receipt's result
- **THEN** the build exits 1 naming the receipt, and `--preview` builds without that figure

### Requirement: One release check

`audit_project.py --release` SHALL require the approvals and the catalog, a verified illustration for every scene, current editions and a folder named by the project ID. `build_edition.py --release` SHALL run the same check and write nothing while it fails. The procedure SHALL be documented once and linked from the workflow, review and Studio skills.

#### Scenario: No approval

- **WHEN** `build_edition.py --release` runs on a book whose text is not approved
- **THEN** it exits 1 with the problems and no output is written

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
