# Design

## Context

Evidence a book already has, all in its folder: versioned working files
(`brief/vNN.md`, `manuscript/vNN[.<lang>].md`, `references/vNN.md`, `artbook/vNN.md`,
`artbook/board-vNN.json`, `scenes/<S>/spec-vNN.md`), art-book reviews
(`artbook/reviews/<version>.json`: selected style and card comments), one receipt per
generator call (`renders/<job>/attempts/vNN.json`: status, `style_used`,
`created_at`, `error`), the render inventory's `selected.attempt`, Studio comments
(`studio/comments.json`) and the audit. File modification times are not evidence:
checkouts reset them.

## Goals / Non-Goals

**Goals:** a repeatable retro that ties every rewrite and regeneration to a stage and
a root cause in a skill; proposals precise enough to become a Kit change; summaries
that aggregate across books.

**Non-Goals:** applying proposals; judging artistic quality; reading chat transcripts
the user did not supply; changing the book format.

## Decisions

- **A separate skill, `story-retro`.** It runs after the workflow, often on an
  abandoned book, and has its own inputs and outputs. Alternative: a stage of
  `story-review` — rejected, review checks one book against its spec, the retro
  checks the process against the Kit.
- **The script collects, the agent judges.** `retro.py timeline` turns files into
  counts and a dated event list; it cannot know why an owner rejected something. The
  signals (`brief_revisions`, `manuscript_revisions`, `references_revisions`,
  `style_changed`, `scene_regenerations`, `*_failed_calls`,
  `text_feedback_after_renders`, `comments`, `audit_problems`, `split_translation`)
  are leads that the skill tells the agent to verify against the files and notes.
- **Versions by file name.** For each family the manifest pointer (or the default
  path) gives the pattern `<prefix>vNN[.<lang>].<ext>`; siblings in the same folder
  are the history. Translation versions are reported per language.
- **Time from receipts and comments only.** `text_feedback_after_renders` counts
  intake or text comments created after the first receipt's `created_at`, the
  observable trace of a missing text approval gate.
- **Comment stages.** Studio comments are classified by artifact path
  (`manuscript/` story, `brief/` intake, `renders/` image generation, a `.<lang>.`
  file translation, ...); art-book review comments by the board card's kind
  (`style`, `character` → characters, `scene` → image generation).
- **Split translations.** Another book in the same library is reported when its
  `language` differs, it is not listed in `translations`, and at least half of the
  scene IDs of the larger manuscript are shared.
- **Audit by subprocess.** `timeline` runs `audit_project.py --quiet` from the same
  Kit and records pass/fail and problem lines; `--no-audit` skips it.
- **Summary schema, validated.** `retro.py check` enforces the shape that
  `aggregate` needs: stage enum, evidence paths relative to the book (with
  `#<comment id>`), integer costs, proposals that name a `story-*` skill and a file
  inside that skill's folder, cross-references between findings and proposals.
- **Never overwrite.** `--output` refuses an existing file; the skill names a second
  retro on the same day `<date>-2`. `retro/` is not added to `project.json`, so Studio,
  the audit and consumers ignore it.
- **Fixture, not personal data.** `tests/fixtures/retro/` is an invented library
  (`trail-hike`, `trail-hike-ru`) that reproduces the five real lessons; the worked
  example in the skill's references is the expected retro for it, so the test checks
  both the signals and that the example's evidence paths exist.

## Risks / Trade-offs

- Heuristic signals can mislead (a manuscript revised on purpose is still a
  "revision"). Mitigation: the skill treats them as leads and requires evidence and a
  root cause per finding.
- The sibling-book check only looks at one library folder. Books split across
  libraries are found only from notes.
