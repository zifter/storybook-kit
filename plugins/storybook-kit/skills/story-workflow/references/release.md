# Release procedure

One procedure for every deliverable (a reading edition, an external-assets edition
for a website, a book handed to the owner), whichever stage or tool asks for it:
[story-workflow](../SKILL.md), [story-review](../../story-review/SKILL.md) and
[Storybook Studio](../../story-studio/SKILL.md) all send you here. Scripts are in
`story-review/scripts/` and need Python 3.11 or newer.

## 1. Check

```sh
python3 <skill-dir>/../story-review/scripts/audit_project.py library/<book-id> --release --quiet
```

`--release` is `--require-approval`, `--require-catalog`, `--require-emotions` and
`--require-review` plus:

- **Approvals:** every text the brief asks for is approved and unchanged, with a
  current passing self-check (a supplied primary text is exempt from the check).
- **Languages:** the book names its primary language, equal to the brief's first
  language; every translation has the primary's scenes in the same order.
- **Emotions:** every visible character in every scene spec has an `Emotion:` line
  with body language and a Must not show bullet that rules out its default face, and
  no character repeats one expression family (the `emotions` section).
- **Review:** every selected scene image has a passing
  [fresh-eyes review record](project.md#review-records) for its exact bytes, from
  another session than the generator's, with every visible character's face and the
  hands described, and no character shows the same observed face across scenes (the
  `review` and `faces` sections).
- **Assets:** every scene in reading order has a selected illustration that is a
  readable PNG, JPEG or WebP, and a selection that names a receipt matches that
  receipt's succeeded result by SHA-256. Selections without a receipt are listed as
  `legacy_provenance` (allowed for books made before receipts; say so to the owner).
  The cover is a readable image and the summary is plain text.
- **Editions:** an existing `edition.json` (primary or translation) names files that
  exist and records the words it was built from (`source.text_sha256`); an edition
  built from other words than the current text must be rebuilt.
- **Compatibility:** the book folder is named by the project ID, and
  `artifacts.contact_sheet` is the HTML gallery, not a JPEG batch sheet.

Stop on any problem and fix it in the stage that owns it: approvals in
[story-approve](../../story-approve/SKILL.md), emotions in the scene specs
([story-write](../../story-write/SKILL.md)), selections and review records in Studio or
[story-review](../../story-review/SKILL.md), images in
[story-imagegen](../../story-imagegen/SKILL.md). A catalog that publishes books (such
as Libra) runs the same check: `audit_project.py <book> --release --quiet`.

## 2. Build

```sh
python3 <skill-dir>/../story-review/scripts/build_edition.py library/<book-id> --release --output library/<book-id>/editions/vNN.html
python3 <skill-dir>/../story-review/scripts/build_edition.py library/<book-id> --release --external-assets --output library/<book-id>/editions/vNN
```

`--release` runs the same check and refuses to write anything while it fails. Both
outputs then follow the approved scene order: a single-language HTML build of a
translation stops when its scenes differ from the primary's, as the external build
always did. Point `artifacts.edition` (and each translation's `edition`) at the new
`edition.json`, so Studio and the website read one edition family in every language.

## 3. Look

Open the new edition in Studio (*Built edition*): switch every language, check that
the overview says each edition has the same words as the current manuscript, and
show the owner. A separate `artifacts.preview` stays a draft: Studio shows it only as
*Draft preview*, never as the built edition.

## Drafts

`build_edition.py --preview` (missing or unverified images are left out, with a
note) and builds without `--release` stay available for drafts and older scripts that
pin the command line. They are never the deliverable.
