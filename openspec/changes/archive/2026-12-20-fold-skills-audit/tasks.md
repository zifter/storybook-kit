# Tasks

## 1. Reader text

- [x] 1.1 `story_text.manuscript_problems`: strict scene grammar with line numbers (F02)
- [x] 1.2 R19, translation check and `build_edition.py` use it; comments stripped before the build (F01)

## 2. Gates

- [x] 2.1 Report `prerequisites` and stale pointers (F03, F06); `Text: supplied`
- [x] 2.2 `Conditions` brief field (F05)
- [x] 2.3 Report `inputs` hashes; approval and audit treat a changed input as stale (F07)
- [x] 2.4 `--require-approval` needs a current passing check (F08)
- [x] 2.5 Requested and deferred languages in `approval.py` and the audit; gates check every language (F10)
- [x] 2.6 `--expect`, `--by owner` default, real dates (F09)

## 3. Translations

- [x] 3.1 `source_text_sha256` and stale translations (F11); failed reports can be rewritten
- [x] 3.2 Bilingual review file, name forms required, copied fields and empty scenes (F12)

## 4. Coverage

- [x] 4.1 Likeness consent and backends (F13)
- [x] 4.2 R26 `boundaries` (F14)
- [x] 4.3 Retelling source required; open optional fields fail; franchise agreement required (F15)
- [x] 4.4 Names from the brief absent from the text fail R21 (F21)

## 5. Illustration

- [x] 5.1 `--require-references`: broken card links, empty cast scenes, world register (F22)
- [x] 5.2 `generate.py --retry` skips `reconcile`; `record_attempt.py --reconciled` (F28)

## 6. Drift and docs

- [x] 6.1 Drift tests: rules table and JSON, paces and age bands, brief fields, rule IDs in docs, README skills
- [x] 6.2 Skills, README, CHANGELOG; cheap P2/P3 items
- [x] 6.3 `openspec validate --strict`, archive
