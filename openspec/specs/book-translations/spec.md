# book-translations Specification

## Purpose

Let one book project hold several language versions of its text that share
the same scenes and illustrations: the translations list in the manifest,
scene alignment between languages, per-language anchoring, and their audit.

## Requirements

### Requirement: Translations in the book manifest

The book manifest SHALL accept an optional top-level `translations` list with `schema_version` 1. Each entry SHALL have `language` (a canonical BCP 47 tag), a non-empty `title` and `manuscript` (a path inside the book), and MAY have `summary`, `translator`, `source`, `characters`, `world` and `edition`. The top-level `title`, `language`, `summary` and `artifacts` SHALL keep describing the primary language. A manifest without `translations` SHALL stay valid and unchanged in meaning.

#### Scenario: Book with an English original and a Russian translation

- **WHEN** the manifest has `"language": "en"` and `translations` with one entry `{"language": "ru", "title": "Гадкий утёнок", "manuscript": "manuscript/v02.ru.md", ...}` whose manuscript has the same scenes
- **THEN** the audit's `translations` section has status `checked`, lists `ru`, and reports no problems

#### Scenario: Existing single-language book

- **WHEN** the audit runs on a manifest without `translations`
- **THEN** the `translations` section has status `none` and the exit status is the same as before the change

### Requirement: Distinct translation languages

Each translation `language` SHALL be a canonical BCP 47 tag, different from the primary `language` and from every other translation.

#### Scenario: Duplicate language

- **WHEN** a translation has the same `language` as the primary or as another translation, or a malformed tag such as `"RU"`
- **THEN** the audit reports a problem naming that translation and exits with a non-zero status

### Requirement: Shared scenes

A translation manuscript SHALL contain exactly the scene IDs of the primary manuscript (or `scene_order`) in the same order, so every language shows the same illustrations.

#### Scenario: Missing scene in a translation

- **WHEN** the primary manuscript has scenes S01, S02, S03 and the `ru` manuscript has S01 and S03
- **THEN** the audit reports that the `ru` scenes differ from the primary scenes and exits with a non-zero status

### Requirement: Scene anchoring per language

A translation MAY point to its own `characters` and `world` registers whose anchors quote its manuscript. The audit SHALL check them with the same rules as the primary registers.

#### Scenario: Stale anchor in a translation register

- **WHEN** the `ru` character register quotes a phrase that is not at the recorded paragraph and offset of the `ru` manuscript
- **THEN** the audit reports a stale anchor for the `ru` translation and exits with a non-zero status

### Requirement: Catalog fields for every language

With `--require-catalog`, the audit SHALL require a valid `summary` (the same format as the top-level summary) for every translation, in addition to the top-level catalog fields.

#### Scenario: Translation without summary under the gate

- **WHEN** the audit runs with `--require-catalog` and the `ru` translation has no `summary`
- **THEN** the audit reports the missing `ru` summary and exits with a non-zero status

#### Scenario: Gate off

- **WHEN** the same book is audited without `--require-catalog`
- **THEN** the missing translation summary is not a problem

### Requirement: Primary language of a translated book

A book with `translations` SHALL name its primary `language`, equal to the confirmed brief's first language, and the audit SHALL check that each translation's `edition.json` names files that exist. The Kit's scripts and Studio SHALL use one language tag grammar.

#### Scenario: No primary language

- **WHEN** a translated book has no top-level `language`
- **THEN** the translations section fails
