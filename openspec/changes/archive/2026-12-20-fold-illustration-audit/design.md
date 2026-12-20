# Design

## Context

The deferred findings sit at handoffs between the illustration scripts, the build and
Studio. The fixes put one implementation behind each contract and keep public command
lines stable.

## Decisions

- **One schema module, two consumers.** `board_schema.py` is stdlib-only and returns
  problems as strings. Studio imports it through `kit.py` (as it already imports
  `story_text` and `approval`) and validates before its pydantic models parse, so both
  sides reject a file with the same reason. The audit reports schema problems only
  under `--require-references`, so default audits of existing books do not change.
- **Studies are jobs, not scenes.** `study_job.py` writes ordinary plan jobs with a
  `kind`, so `generate.py`, `record_attempt.py`, receipts and Studio need no new path.
  Style options are the only kind planned without a chosen style; every other kind
  carries the style used. `--next` is a pure report, which is the text-only stop.
- **Freeze by comparison.** A composition folder is reused only when every file that
  would be written is byte-identical; otherwise a new `vNN`. This keeps visual reuse
  (the prompt fingerprint still matches across folders) while review history (checks,
  style, spec) can never be rewritten under a receipt.
- **Candidates in settings.** A candidate is the same job ID with
  `settings.candidate`: receipts stay in `renders/<scene>/attempts/` where Studio
  already looks, and the candidate enters the fingerprint so it is a new image.
- **Backend identity beside the fingerprint.** The input fingerprint is unchanged so
  existing receipts keep matching. The backend's effective settings are compared
  separately; a mismatch is a status (`other_backend`) and a choice, not a reuse or a
  rerun. Legacy receipts compare by backend name.
- **Format from bytes.** The suffix of the stored file comes from the sniffed format;
  storage failures are caught inside `finish`, so a receipt is always resolved.
- **Verification shared by build and audit.** `edition_assets.py` holds the image
  checks and the receipt provenance; the build uses it for every image and
  `audit_project.py --release` for every scene. Legacy selections (no receipt) pass
  and are listed as `legacy_provenance`.
- **Release is a flag, not a new script.** `--release` composes the existing
  requirements plus the new checks; `build_edition.py --release` calls the same
  function. One reference page documents it and three skills link to it.
- **Edition family in Studio.** With an external edition, it is the reading of every
  language; a separate `preview` becomes a draft with its own banner. Books with only a
  preview read as before.
- **Profiles as data.** Profiles live in `story-rules.json` beside the rules, with a
  drift test against the Markdown table. Advisory rules are still scored and shown;
  only the gate (`must_failed`, `should_failed`) ignores them.
- **Unsegmented languages.** Rather than a weak tokenizer, the four count-based rules
  take the review file's verdict from a timed reading for those languages.
- **Approval history.** An append-only list in `project.json` with UTC times; the
  retrospective uses the first primary approval time and treats undated receipts as
  their own signal.
- **Previews outside the book.** Pillow is added to Studio's pinned dependencies; the
  cache key includes the file's size and mtime and the URL carries a version so a
  changed image is refetched. Without Pillow the original is served.

## Risks

- A book whose selected image is not a readable image or not its receipt's result no
  longer builds without `--preview`. This is the intended fix; the error names the
  scene and the reason.
- Recomposing an old book makes one new attempt folder (the old one lacks `spec.md`
  and `inputs.json`); the prompt fingerprint is the same, so no paid work repeats.
