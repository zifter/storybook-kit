# Proposal

## Why

The Kit is strong on illustration but has one short skill for the story itself,
`story-write`. The owner wants the Kit to generate the story from an idea to an
approved manuscript, with explicit rules a draft is checked against. The last books
lost most of their time before the first picture: a lullaby written when an
adventure hike was wanted, a generic pine forest instead of the real trail, a style
chosen without asking, the text never shown before the images were made, two books
made instead of one multilingual book, and a request for a Pokémon that has to
become an original creature. Each of these is a missing question, a missing rule or
a missing gate in the story stages.

## What Changes

- Five new skills, run before any illustration stage:
  - `story-brief`: ask and confirm the reader (name, age), occasion, read-aloud
    time, genre, setting, plot type, real places and people, companions, franchise
    requests, tone, things to avoid, languages, names and style source; write
    `brief/vNN.md`. Unknown points are asked, never assumed.
  - `story-research`: facts of every real place in the brief in
    `references/setting-vNN.md` before writing.
  - `story-plan`: two or three concepts for the owner to choose or merge, then a
    beat sheet `plan/outline-vNN.md` with scenes, pages and the word budget.
  - `story-approve`: show the full text, record `manuscript_approval` in
    `project.json`; the gate before references, art book, render and image generation.
  - `story-translate`: translations of the same book (`translations`), keeping
    scenes, names, rhythm and length, checked and approved per language.
- `story-write`: drafts from the beat sheet, self-reviews against the new story
  rules with a scored report and revises; scene anchoring moves after approval.
  Its existing rules stay.
- Story rules: `story-write/references/story-rules.md` and `story-rules.json`, 23
  rules with IDs, `auto` or `judged`, `must` or `should`, and the condition they
  apply under.
- `story-write/scripts/story_check.py` (stdlib): `brief`, `target`, `stats`,
  `outline`, `report` and `translation`.
- `story-approve/scripts/approval.py`: `record` and `check`.
- `audit_project.py`: an `approval` section and `--require-approval`.
- `story-workflow`: the new stage order. `story-references`, `story-artbook`,
  `story-render`, `story-imagegen` check the approval; the art book waits for the
  owner's style choice.
- `story-retro`: stage checklist and known failure patterns point at the new rules
  and gates; the franchise lesson is added; `retro.py timeline` reports
  `renders_before_approval`.
- Synthetic fixture `tests/fixtures/story/` and `tests/test_story.py`; README,
  CHANGELOG, version 0.8.0.

## Unchanged

- Existing books stay valid. `manuscript_approval` and the new artifact keys
  (`setting`, `concepts`, `outline`, `manuscript_check`) are optional top-level or
  `artifacts` keys; `schema_version` stays 1; Studio ignores the unknown keys.
- The audit's exit code for a book without `manuscript_approval` is unchanged unless
  `--require-approval` is given; `--quiet` and `--json` output keep their format with
  one more possible section name, `approval`. Libra's pinned
  `--require-catalog` run and ya-place's `--quiet` import keep working.
- Every existing script path, flag and output field; `compose_prompt.py` and
  `generate.py` do not enforce the gate themselves (the skills do), so scripted
  renders of existing books are unaffected.
- The retro example and its five findings.

## Impact

- New: `plugins/storybook-kit/skills/story-{brief,research,plan,approve,translate}/`,
  `story-write/references/story-rules.{md,json}`, `story-write/scripts/story_check.py`
  and `story_text.py`, `story-approve/scripts/approval.py`, `tests/test_story.py`,
  `tests/fixtures/story/`.
- Changed: `story-workflow`, `story-write`, `story-references`, `story-artbook`,
  `story-render`, `story-imagegen`, `story-retro` (SKILL.md and retro format),
  `story-workflow/references/project.md`, `audit_project.py`, `retro.py`,
  `tests/test_distribution.py`, README, CHANGELOG, both plugin manifests (0.8.0).
- Specs: new capability `story-generation`; `kit-distribution` lists the new skills;
  `book-retrospective` adds the approval signal and the failure patterns.
