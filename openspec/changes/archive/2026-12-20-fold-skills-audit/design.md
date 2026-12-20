# Design

## Context

The audit found false passes at stage handoffs. The fixes add checks where a later
stage trusts an earlier one, without breaking existing books: new strictness lives in
the new-story report, in the release flags (`--require-approval`,
`--require-references`) and in the illustration gate that the skills call.

## Decisions

- **One scene grammar.** `story_text.manuscript_problems` is the single strict check
  (exact `## Sxx | Heading | Image`, unique, non-empty, no other heading inside the
  scenes). R19, the translation check and `build_edition.py` use it, so approval and
  the edition cannot read different text. The approval hash is unchanged, so no
  existing approval goes stale; comments are removed before the build instead.
- **Readiness beside the score.** The rule score stays as it was; `prerequisites` is
  a separate list that keeps `ok` false. This keeps the rules table stable and makes
  "ready to show" mean "the inputs the rules assume exist".
- **Inputs by hash.** The report stores the hashes of its inputs; the approval and
  the audit recompute them. Rules changes are recorded but not enforced, so a Kit
  upgrade does not make every approval fail.
- **Publication needs a passing check.** The owner's approval stays a record of the
  owner's decision; publication separately needs a current passing check, with
  owner overrides limited to measured rules. Supplied text is exempt for the primary.
- **Requested languages come from the brief.** The confirmed brief is the source of
  the language set; `Deferred languages` records the owner's decision to add one
  later. The gates use `approval.py check` without `--primary`.
- **Translation freshness by words.** `source_text_sha256` uses the same words hash
  as approvals, so link-only primary versions keep the translation approved.
- **Bilingual review as a file.** Meaning cannot be counted; a review file with six
  named verdicts is the evidence the check requires.
- **Strict references only under the flag.** Broken card links, empty cast scenes and
  a missing world fail only with `--require-references`.
- **Reconcile before retry.** An unknown outcome is resolved explicitly by the agent
  with what it checked; only then is it retry-eligible.

## Follow-up (after Studio 0.10.0)

F23 shared board and register schemas with Studio; F25 first-study bootstrap; F26
frozen attempt inputs and scoped plans; F27 backend fingerprints; F29 output format
detection; F31 asset verification at build; F32 one release procedure; F34 one
edition family per language switch; and the remaining P2/P3 items listed in the PR.

## Risks

- Books already approved without check reports fail `--require-approval` until
  their reports are written. That is the finding; the fix is to run the report.
- `--require-references` is stricter; series gates on existing books may need a world
  register or a `reason` per empty scene.
