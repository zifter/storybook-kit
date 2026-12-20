## ADDED Requirements

### Requirement: Edition records its source

`edition.json` of an external-assets edition SHALL contain `source`: the book-relative `manuscript` path the edition was built from and the `text_sha256` of its read-aloud words, computed as `approval.py` computes it. Consumers that do not know `source` ignore it.

#### Scenario: The edition names its source

- **WHEN** an external-assets edition is built while `artifacts.manuscript` is `manuscript/v02.md`
- **THEN** `edition.json` `source.manuscript` is `manuscript/v02.md` and `source.text_sha256` equals the approval digest of that file
