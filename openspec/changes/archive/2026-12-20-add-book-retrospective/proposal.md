# Proposal

## Why

The Kit stores a lot about how a book was made: every manuscript, brief and
reference version, art-book boards and reviews, one receipt per generator call,
the render selection, Studio comments and the audit. Nobody reads it back once the
book is done. The last books lost most of their time to the same few process
gaps: a lullaby written when the owner wanted a hiking adventure, a generic pine
forest instead of a real trail, a pencil style picked without asking and replaced
by the owner's reference image, images made before the owner saw the text, and a
second book made for a translation instead of one book with a language switch.
These are gaps in the skills, and each one only shows up after the fact.

## What Changes

- New skill `story-retro` (`plugins/storybook-kit/skills/story-retro/`): after a book
  is finished or abandoned, it collects the evidence, finds problems by stage
  (intake, story, references, style, characters, image generation, audit and build,
  translation) with evidence, root cause and cost, and proposes concrete changes to
  named skill files. It proposes; it never edits other skills or the book.
- Output: `library/<id>/retro/<date>.md` (report) and `retro/<date>.json` (summary
  for aggregation across books).
- New script `story-retro/scripts/retro.py` (Python 3.11+, stdlib only):
  `timeline <book> [--notes FILE] [--no-audit] [--output FILE]` collects versions,
  style choices, receipts, comments, the audit and sibling books into JSON with
  per-stage signals; `check <summary.json>` validates a summary;
  `aggregate <library>` totals retros by stage and by skill.
- A reference with the stage checklist, the known failure patterns, the report
  format and the summary JSON format; a worked example built on a synthetic fixture
  that reproduces the five lessons above.
- README section "Book retrospective", skills table, CHANGELOG, version 0.7.0.

## Unchanged

- Books, `project.json` and every existing script, flag and output field. The
  retrospective reads a book and writes only under `retro/`; books without a retro
  are unaffected and `retro/` is not a manifest artifact.
- The other skills' text: the worked example's proposals are examples, not applied
  here.
- Libra and ya-place keep working with the same pinned scripts.

## Impact

- New: `plugins/storybook-kit/skills/story-retro/` (SKILL.md, references, script),
  `tests/test_retro.py`, `tests/fixtures/retro/`.
- Changed: `tests/test_distribution.py` (ninth skill), README, CHANGELOG, both plugin
  manifests (0.7.0).
- Specs: new capability `book-retrospective`; `kit-distribution` lists the new skill.
