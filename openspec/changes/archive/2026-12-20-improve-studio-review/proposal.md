# Proposal

## Why

A UX audit of Storybook Studio on two real books (December 2026) found that Studio
shows the right files but does not say which version is on screen or whether it is
safe to use for the next step. Both books said "Ready to read" while 9 of 14 scenes of
one built edition told a different story from the current manuscript, in each
language. The overview gave no stage, brief, approval, sheet or audit status, so an
owner could carefully review the wrong words and an agent could not tell which
approvals were missing. Several actions were broken outright: every receipt link
returned 404, the standalone view of an external-assets edition lost every image, and a
contact sheet saved as one image was described as empty. Comparing render attempts
meant scrolling past the spec, history had no route, drafts were lost on navigation,
the language reset between views, and the height line-up was filed under scene studies.

## What Changes

- **Current versus built**: the manuscript view is labelled "Current manuscript" and
  the reading view "Built edition", each with its file, language, approval and source
  version; when their words differ, both show "N scenes differ" with links to the
  comparison. `build_edition.py --external-assets` records `source` (manuscript and
  `text_sha256`) in `edition.json`; older editions are compared by text or reported as
  "Source unknown".
- **Book overview** with decisions and evidence, aligned with the 0.9.0 skills: stage
  and next step from `story_check.py status`, brief confirmation, text approval and
  self-check per language from `approval.py`, edition freshness, cast approval
  (`cast_approval`), turnaround and expression sheets (`<character>-expressions`) and
  the height line-up (`lineup`), the chosen style, and the project audit next to the
  publishing check (`--require-approval`) with dates and loading/error/retry states.
  JSON at `/api/review` and `/api/audit`.
- **Standalone built edition** page that resolves separate image files through Studio;
  raw HTML may load images from the same book (`img-src 'self'`), still sandboxed.
- **Receipt detail view** per render attempt, linked from every attempt card.
- **Contact sheet**: a single-image sheet displays whole; the selected scenes are shown
  in reading order; "no selections", "cannot parse" and "image unavailable" differ.
- **Scene comparison**: the spec stays in view beside a strip of every attempt and two
  equal images (selected baseline first, any pair by URL); previous/next scene; counts
  separate images from failures; a selection without a receipt is named and kept.
- **Versions and changes** per language with current, approved and built markers,
  earlier versions read-only, and a scene-by-scene word diff.
- **Safe drafts and clear feedback**: comment drafts persist per target until saved,
  validation clears, each status sits next to its control, failed loads offer Retry,
  Select names the scene, attempt and "next build", the paragraph editor says "Save as
  new version" and what it does to the approval.
- **Sticky language and scene** across the manuscript, edition, overview and versions.
- **Cast** page with sheets, expression sheets and the line-up together, their place in
  the cast approval and earlier review notes; legacy line-up IDs `family-height` and
  `scale` are recognised.
- Clearer names, readable error pages, skip link to the book content, stronger focus
  and field contrast, no duplicate edition title.
- Version 0.10.0.

What stays unchanged: the book format (`schema_version` 1) and every file Studio
writes, with the same formats; script paths, flags and existing output fields
(`edition.json` gains only the optional `source`); the 127.0.0.1-only binding; Studio
never records an owner approval. Existing books need no change: legacy briefs, boards
and editions are shown with explicit "unknown" or "legacy" states.

## Impact

- Studio: `storybook_studio/` (new `kit.py`, `versions.py`, `overview.py`,
  `history.py`; reworked library, variants, characters, artbook and static files).
- `story-review/scripts/build_edition.py` (`source` in `edition.json`).
- Docs: README Studio section, `story-studio` and `story-review` skills, CHANGELOG.
- Tests: `tests/studio/test_review.py` on a synthetic fixture library; `test_edition.py`.
