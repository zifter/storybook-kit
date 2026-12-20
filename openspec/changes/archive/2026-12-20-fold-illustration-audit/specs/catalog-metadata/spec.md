## ADDED Requirements

### Requirement: Readable cover and plain summary

The audit SHALL accept a cover only when its bytes are a PNG, JPEG or WebP whose pixel size can be read, and a summary only when it is plain text without HTML or Markdown.

#### Scenario: A text file named cover.png

- **WHEN** `artifacts.cover` is a text file with a `.png` name
- **THEN** the catalog section is invalid
