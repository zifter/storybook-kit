## ADDED Requirements

### Requirement: Primary language of a translated book

A book with `translations` SHALL name its primary `language`, equal to the confirmed brief's first language, and the audit SHALL check that each translation's `edition.json` names files that exist. The Kit's scripts and Studio SHALL use one language tag grammar.

#### Scenario: No primary language

- **WHEN** a translated book has no top-level `language`
- **THEN** the translations section fails
