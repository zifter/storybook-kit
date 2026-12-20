# catalog-metadata Specification

## Purpose

Describe a book for catalogs such as the Libra website: optional genre, reader
age, language and summary fields in the book manifest, the genre vocabulary,
and how the audit validates them without breaking existing books.

## Requirements

### Requirement: Optional catalog fields

The book manifest SHALL accept the optional top-level fields `genre`, `age`, `language` and `summary` with `schema_version` 1. A manifest without any of them SHALL remain valid, and the audit SHALL not report catalog problems for absent fields unless catalog completeness is required.

#### Scenario: Existing book without catalog fields

- **WHEN** the audit runs on a book whose manifest has only `schema_version`, `id`, `title` and `artifacts`
- **THEN** the report has a `catalog` section with status `missing` and no problems
- **AND** the exit status is the same as before the change

#### Scenario: Complete catalog fields

- **WHEN** the manifest has `"genre": "fairy-tale"`, `"age": "3-6"`, `"language": "ru"` and a two-sentence `summary`
- **THEN** the `catalog` section has status `checked` and no problems

### Requirement: Genre from a closed vocabulary

`genre` SHALL be a single string equal to one ID of the genre vocabulary shipped with the Kit. The vocabulary SHALL be documented for authors and available in a machine-readable file with the same IDs.

#### Scenario: Unknown genre

- **WHEN** the manifest has `"genre": "fairytale"`
- **THEN** the audit reports a problem naming the unknown genre and exits with a non-zero status

#### Scenario: Documentation matches the vocabulary

- **WHEN** the regression tests compare the documented genre IDs with the machine-readable vocabulary
- **THEN** both contain exactly the same IDs

### Requirement: Age as a minimum or a range

`age` SHALL be a string in the form `N+` (minimum reading age) or `N-M` (recommended range), where N and M are integers from 0 to 18 without leading zeros, M is greater than N, and the separator is an ASCII hyphen.

#### Scenario: Valid ages

- **WHEN** `age` is `"3+"` or `"6-9"`
- **THEN** the audit reports no age problem

#### Scenario: Malformed age

- **WHEN** `age` is `"6"`, `"9-6"`, `"6–9"` with an en dash, `"21+"` or the number `6`
- **THEN** the audit reports an age problem and exits with a non-zero status

### Requirement: Language as a BCP 47 tag

`language` SHALL be a well-formed BCP 47 tag of the form `language[-Script][-REGION][-variant]` in canonical case: lowercase language, title-case script, uppercase region, lowercase variants.

#### Scenario: Valid tags

- **WHEN** `language` is `"ru"`, `"en-GB"` or `"sr-Latn-RS"`
- **THEN** the audit reports no language problem

#### Scenario: Invalid or non-canonical tag

- **WHEN** `language` is `"russian"`, `"en_GB"` or `"EN-gb"`
- **THEN** the audit reports a language problem and exits with a non-zero status

### Requirement: Short summary

`summary` SHALL be a single plain-text paragraph of one to three sentences and at most 400 characters, without line breaks.

#### Scenario: Too long a summary

- **WHEN** `summary` has four sentences, contains a line break, is empty or exceeds 400 characters
- **THEN** the audit reports a summary problem and exits with a non-zero status

### Requirement: Raster cover artifact

When present, `artifacts.cover` SHALL point to a raster image file inside the book with a `.jpg`, `.jpeg`, `.png` or `.webp` extension.

#### Scenario: Cover is not a raster image

- **WHEN** `artifacts.cover` points to `cover.html` or to a file that does not exist
- **THEN** the audit reports a cover problem in the `catalog` section and exits with a non-zero status

### Requirement: Required catalog completeness

When run with `--require-catalog`, the audit SHALL fail unless `genre`, `age`, `language`, `summary` and `artifacts.cover` are all present and valid.

#### Scenario: Missing field under the gate

- **WHEN** the audit runs with `--require-catalog` on a book without `summary`
- **THEN** the `catalog` section reports `summary` as missing and the exit status is non-zero

#### Scenario: Gate off by default

- **WHEN** the same book is audited without `--require-catalog`
- **THEN** the missing `summary` is not a problem

### Requirement: Workflow fills catalog fields

The story workflow SHALL write `genre`, `age` and `language` into `project.json` when it creates a book, using the user's brief, and SHALL add or update `summary` once a manuscript exists and whenever the current manuscript changes the story.

#### Scenario: New book from a brief

- **WHEN** a user asks for a picture book for a six-year-old in Russian
- **THEN** the new `project.json` contains a vocabulary `genre`, an `age` such as `"5-7"` or `"6+"`, and `"language": "ru"`

### Requirement: Readable cover and plain summary

The audit SHALL accept a cover only when its bytes are a PNG, JPEG or WebP whose pixel size can be read, and a summary only when it is plain text without HTML or Markdown.

#### Scenario: A text file named cover.png

- **WHEN** `artifacts.cover` is a text file with a `.png` name
- **THEN** the catalog section is invalid
