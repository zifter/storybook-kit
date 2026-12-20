# Proposal

## Why

An independent audit of v0.8.0 (40 findings, 24 P1) found that the story pipeline's
stage handoffs can pass work that the owner never saw or that failed its checks. A
manuscript under a draft brief scored 22/22 and was called ready for approval. An
approval over a failed `must` rule passed the publication audit. A requested language
with no translation passed every gate. A translation stayed approved after its
primary changed. An editorial HTML comment reached the reader edition. A scene
written as `###` disappeared from the book while the report stayed green. All three
strict audit flags passed a book with a broken cast link. An unknown render outcome
could be paid for twice with `--retry`.

The coordinator split the audit: the story and gate P1s ship in 0.9.0 with the
dogfood fixes; the illustration-chain and Studio P1s (F23, F25, F26, F27, F29, F31,
F32, F34) follow after the Studio 0.10.0 release.

## What Changes

- **Reader text (F01, F02).** One strict scene grammar shared by R19, the
  translation check and `build_edition.py`: exact `## S01 | Heading | Image`
  headings, unique IDs, text under each, and no other heading inside the scenes,
  reported with line numbers. HTML comments never reach an edition.
- **Pointers and readiness (F03, F06).** The report lists `prerequisites` for a new
  story (a confirmed brief the pointer resolves to, the setting research for a real
  place, a concept with `## Choice`, an outline with the same scenes in the same
  order) and is not `ok` while one is missing. `Text: supplied` needs only the brief.
- **Conditions (F05).** An optional `Conditions` brief field holds the owner-confirmed
  rule conditions and replaces the English/Russian keyword inference.
- **Checks bound to inputs (F07).** The report records `inputs` (hashes of the
  manuscript, brief, outline, setting, concepts, review and rules); the approval
  does not link a stale report, and the audit treats it as stale.
- **Failed musts (F08).** `audit_project.py --require-approval` needs a current
  passing check for every approved text (the supplied-text primary is exempt).
- **Languages (F10).** The approval gate and the audit add a `missing` entry for
  every translation language the confirmed brief asks for, unless listed in
  `Deferred languages`; `check --language` reports a named language without a text.
  The illustration gates run `approval.py check` for every requested language.
- **Translations (F11, F12).** A translation approval records the primary's words
  (`source_text_sha256`) and goes stale when they change. A failed check report can
  be rewritten. The translation check requires a bilingual review file (meaning,
  facts, names, boundaries, rhythm, landing), a name form for every name the primary
  uses, translated headings and image descriptions, and text in every scene.
- **Likeness decision (F13).** A photo likeness records the consent (who may allow
  it and agreed) and the image generators that may receive the photos; the agent
  stops before using a photo while either is open.
- **Boundaries (F14).** Story rule R26 `boundaries` (judged, must): every item of the
  brief's Avoid list holds in the text and image descriptions; the same list goes
  into scene specs, the bilingual review and the image review.
- **Sources (F15).** A retelling needs its Retelling source; an optional field left
  open fails; a franchise substitute needs the owner's agreement.
- **Names (F21).** A name from the brief's Names missing from the text fails R21.
- **Strict reference audit (F22).** `--require-references` also fails on a manuscript
  link to a missing character card, a register scene with no cast and no `reason`,
  and a missing world register.
- **Spend (F28).** `generate.py --retry` never runs a `reconcile` job;
  `record_attempt.py --reconciled "<what was checked>"` resolves it first.
- **Approval record (F09).** `--expect <text_sha256>` refuses words the owner did not
  see; `--by` defaults to `owner`; dates must be real.
- **Drift tests.** CI compares the rules table with `story-rules.json` row by row,
  the documented paces and age bands with the code, the brief format with the fields
  the check reads, rule IDs mentioned in docs with the rules, and the README's skill
  list with the plugin.
- Cheap P2/P3: numbered open questions, a required `## Open questions` section, bare
  `2-3` minutes, zero minutes and a non-positive `--wpm` rejected, duplicate
  languages, `ask before choosing` accepted as an answer, the local
  `marketplace add ./` command, a historical label on the worked retro example, and
  reciprocal finding and proposal references in `retro.py check`.

## Unchanged

- Script paths and flags; existing output fields; `schema_version` 1. New fields:
  `prerequisites`, `inputs` (report); `source_text_sha256` (translation approval);
  `broken_character_links`, `scenes_without_cast` (audit graph); brief fields
  `Conditions`, `Text`, `Deferred languages`.
- The default audit's exit code for existing books. The stricter behaviour is under
  `--require-approval` and `--require-references`, which are release and series
  gates.
- Studio is not changed.

## Capabilities

### Modified Capabilities

- `story-generation`: reader text, readiness, inputs, publication gate, languages,
  translation freshness and review, likeness consent, boundaries, sources, names,
  strict reference audit, retries.
- `kit-distribution`: drift tests.
- `book-retrospective`: reciprocal references in the summary check.
