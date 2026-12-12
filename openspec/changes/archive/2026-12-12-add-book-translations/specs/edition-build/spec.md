## ADDED Requirements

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
