# Proposal

## Why

A family book was published with one character's face (one raised brow, a sideways
glance, pursed lips, a head tilt) in four middle scenes in a row, and a child's two
pushing hands drawn as mirrored copies. It passed every gate. A QC gap investigation of
v0.11.0 found why: every check of a drawn image is an instruction to the agent that
drew it, while the scripts only check spec text and file hashes. The turnaround sheet,
the only character input of every scene, carries an expression and is sent with
"match exactly"; the expression sheet is never sent to the generator; the `emotions`
audit compares label strings, so "puzzled", "curious" and "thinking" pass as three
emotions; `--release` leaves emotions out; nothing in the Kit mentions hands; and the
retrospective cannot see that the owner complained about faces twice.

## What Changes

- **Review record (F1).** A per-image record `renders/<job>/attempts/vNN.review.json`
  with the reviewed image's SHA-256, the reviewer and generator sessions, per-character
  observed faces, per-hand observations, a verdict per `checks.json` line, an overall
  verdict and owner overrides. `review_record.py start | compare | check` writes and
  verifies it. Receipts record `generator_session` (`--session` or
  `$STORYBOOK_SESSION`). The audit gains `review` and `faces` sections and
  `--require-review`.
- **Fresh-eyes review (F2).** `story-review` requires a different agent session to
  review each selected image, blind description first (brows, gaze, mouth, tilt; per
  hand: fingers, left/right, palm/back, mirrored copy), then the comparison with the
  plan, with a fixed faces and hands checklist that names a repeated face's scene.
- **Neutral identity, plan sent as images (F3).** Turnaround sheets are drawn with a
  neutral face (`story-artbook`, `study_job.py`); the owner confirms it
  (`approval.py record --cast --neutral-confirmed`). `compose_prompt.py` attaches the
  expression sheet with "use only the row labelled `<emotion>`", tells the generator not
  to copy the turnaround sheet's expression or head tilt, and puts the emotions in a
  `FACES AND BODY` block.
- **Gates (F4).** `--release` and `release_check` include `--require-emotions` and
  `--require-review`.
- **Cheap P1s that support them.** Expression families and a per-character rule for
  the default face in the `emotions` section (F5); cross-scene face repetition from the
  review records (F6); hands lines and checks for characters whose hands the spec puts
  to work (F7); `comment_themes` and `recurring_complaint` retro signals and two new
  failure patterns (F8).
- A synthetic fixture that the v0.11.0 audit passes and v0.12.0 fails, with tests.

## Unchanged for existing books and consumers

- `project.json` stays `schema_version` 1; `generator_session`,
  `neutral_faces_confirmed`, the review records and the `checks.json` keys `hands` and
  `people` are optional additions, and books without them stay valid.
- The default audit (no flags) only warns about missing reviews; its exit code
  changes only through the stricter Must-not-show and family rules, which are warnings
  without `--require-emotions`.
- Script paths and existing flags keep working. Stricter behaviour is limited to
  `--release`, `--require-review`, `--require-emotions`, `approval.py record --cast`
  (needs `--neutral-confirmed`) and `approval.py check --cast` (an approval without the
  confirmation is `unconfirmed`). Consumers that pin `--release` (Libra) get the new
  checks with the new tag; that is the intent.
