# Proposal

## Why

The independent audit of v0.8.0 (40 findings, 24 P1) was split. 0.9.0 fixed the
story and gate P1s; the illustration-chain and Studio P1s (F23, F25, F26, F27, F29,
F31, F32, F34) and the P2/P3 follow-ups listed in the 0.9.0 PR were deferred until
after the Studio 0.10.0 release. The Studio UX audit (0.10.0) also left sized image
previews and a screen-reader pass undone.

The deferred P1s are false passes and paid rework in the illustration chain: Studio
rejected boards and registers that the audit and the composer accepted; the first
style study could not be planned because the composer needs a chosen style; a reused
attempt folder was rewritten under a receipt that named the old inputs; a backend
switch reused another generator's result; a JPEG from a backend stranded its receipt;
the build accepted a text file named `cover.png` and selections with missing
receipts; each entry point checked a different subset before release; and switching
language in Studio could switch to another build.

## What Changes

- **Shared schema (F23).** `board_schema.py` validates the board and the register for
  the audit, the composer, the study planner and Studio. `place` and `prop` cards.
- **Studies before scenes (F25).** `study_job.py` plans style options, sheets, the
  line-up, place and prop cards and the cover; `--next` lists the first missing step.
- **Frozen attempts (F26).** Composition folders are never rewritten; candidates
  (`--candidate`) and scoped plans (`--scope`, `retired`).
- **Backend fingerprint (F27).** Effective settings resolved before planning, shown in
  the dry run and recorded; `other_backend` instead of silent reuse.
- **Output formats (F29).** Format read from the bytes; a corrupt output fails its
  receipt, keeps the bytes and does not stop the batch.
- **Assets at build (F31).** Image bytes and receipt digests checked by the build;
  real covers and plain-text summaries in the audit; edition links checked.
- **One release procedure (F32).** `audit_project.py --release`,
  `build_edition.py --release`, `references/release.md` linked from three skills;
  aligned scenes for single-language builds.
- **One edition family (F34).** Studio reads every language from the external edition
  when there is one; a separate preview is a draft. The default reader has `<head>`.
- **P2/P3 follow-ups.** F09 supplied and adapted branches; F16 rule profiles; F17
  primary language and one tag grammar; F18 age source; F19 ceiling, range and
  unrounded comparisons; F20 CJK sentences, manual measurement and two-scene refrains;
  F24 spec anchors and visibility; F30 begin and finish receipts; F33 Studio list-field
  editing, catalog title and renewal notes; F35 contact-sheet compatibility; F37
  *At a glance* in every skill and resume decisions; F38 approval history in the
  retrospective; F40 the cross-stage tests for all of the above.
- **Studio from 0.10.0.** Sized previews with Pillow cached outside the book, and a
  screen-reader pass checked on every fixture page.

## Unchanged

- `schema_version` 1; script paths, existing flags and output fields. New manifest
  (`approval_history`), plan (`retired`, `settings.candidate`), receipt (`effective`,
  `checks_sha256`, `approved_text_sha256`, `inputs_not_sent`) and report (`age`,
  `profile`, `advisory`) fields are optional; existing books, plans and receipts stay
  valid, and a receipt without `effective` matches by its backend name.
- The default audit passes books it passed before unless they contain broken data it
  now detects (an unreadable cover, a summary with markup, a translated book without
  its primary language, a translation edition naming missing files).
- Studio still binds 127.0.0.1 only and writes books only in the Kit's formats;
  previews live outside the book.
