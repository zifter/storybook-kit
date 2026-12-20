---
name: story-render
description: Render story illustrations from scene specs and an art book. Use for candidate compositions or a targeted redraw.
---

# Render illustrations

## At a glance

- **Needs:** approved texts in every language, an approved cast, scene specs and a chosen style with its prompt file.
- **Stop when:**
  - `approval.py check` or `check --cast` exits non-zero.
  - `study_job.py <book> --next` names a missing study.
  - `compose_prompt.py` rejects an anchor, a world state or the board.
- **Leaves:** frozen compositions in `scenes/<S>/attempts/vNN/` and jobs in `renders/plan.json`.

Rendering needs an approved manuscript. Run `python3 <skill-dir>/../story-approve/scripts/approval.py check <book>` (every requested language) first and stop on a non-zero exit: go back to the [approval gate](../story-approve/SKILL.md). Scenes also need an approved cast: before the first scene job, run `approval.py check <book> --cast` and stop on a non-zero exit; go back to the [art book](../story-artbook/SKILL.md#cast-turnarounds-and-line-up). Turnaround sheets and the line-up themselves are rendered before that approval. The scripts need Python 3.11 or newer (`python3 --version`).

Check that the scene's quote matches the manuscript version, necessary references are readable and identified by version, and the image tool supports the required format and inputs. Check the agreed limit before spending on paid generation. For a full series, use the visual board and representative study selected at the art-book stage. Read any [Studio comments on the scene](../story-workflow/references/project.md#review-and-editing-in-storybook-studio). Read the [current board review](../story-workflow/references/artbook-board.md) for the user’s selected style and any relevant scene comments. Record the board version, the actual style ID and revision, and the specific approved inputs using the [style dependency contract](../story-workflow/references/style-dependencies.md). When a style changes, run the dependency check and use its affected targets to plan the requested regeneration. A readiness request ends with the findings and any missing inputs.

Before a new full series, use the [project audit](../story-review/scripts/audit_project.py)
with `--require-references --require-approval` to check the approval, scene coverage, visible-state references and
[world register](../story-workflow/references/world.md) continuity.

## Compose the prompt from the project files

Scripts are named relative to `<skill-dir>`, the folder that holds this SKILL.md (for example the plugin cache of the host). Run them with that path from the workspace that holds the book, with Python 3.11 or newer: the book path stays relative to your working directory.

Run [compose_prompt.py](scripts/compose_prompt.py) for the scenes instead of writing prompts by hand:

```sh
python3 <skill-dir>/scripts/compose_prompt.py <book> S01 S02 --generator codex-imagegen
```

It reads the scene spec's `## Anchor` (the exact words of the scene, checked against
the approved text: a quote that is not there stops the job), `## Render brief`,
`## Must show` and `## Must not show` sections (every line of the two lists is a
criterion, bullet or not; a section it does not read is named in `warnings`), the visible characters and states from the [character register](../story-workflow/references/characters.md),
the time of day and the current state of every place, prop and condition from the
world register, and the selected style card's study image and `prompt` text. It
writes `scenes/<S>/attempts/vNN/prompt.md`, `checks.json`, `style.json`, a copy of
the spec (`spec.md`) and the ordered inputs with their hashes (`inputs.json`), and
adds the job to `renders/plan.json`. A world subject listed as visible in a scene where
it does not exist stops the job; a state with no `prompt` of its own is described by
its `description`.

Faces and hands get their own handling. A character's turnaround sheet is attached
for identity only ("match face shape, hair, proportions and clothing; do not copy the
facial expression or head tilt from this sheet"); the character's expression sheet
(`<character>-expressions`) is attached after it with "use only the row labelled
`<emotion>`" from the spec's `Emotion:` line. Those lines move out of MUST SHOW into a
`FACES AND BODY` block right after the characters, together with a hands line for
every character the spec puts to work with its hands (push, hold, carry, point, ...,
or the Russian equivalents). `checks.json` gets a `hands` check for each of them and a
`people` list (character, emotion, hands) that the [fresh-eyes review
record](../story-review/SKILL.md#fresh-eyes-review) is checked against.

The composed prompt spells out what a generator otherwise invents: subjects that
do not exist yet or any more, how a changed place looks if it shows up in the
background, what a window shows at night, no extra characters and no duplicated
buildings. An attempt folder is frozen: it is reused only when every one of its files
would be identical, and any change (the board version, a check, the spec, an input)
makes a new `vNN`, so a receipt never points at files that changed after the call.

- `--candidate b` composes another candidate of the same scenes as a separate job
  (its own receipts, `settings.candidate`), without replacing the first.
- `--scope` keeps only the jobs composed now in the plan; the others move to
  `retired` and no longer run. Use it to keep a batch to the scenes under review.

## Before the first scene: studies

The composer needs a chosen style with a study image and a `prompt` file, and an
approved cast. Those images are planned with
[study_job.py](scripts/study_job.py), outside the scene order:

```sh
python3 <skill-dir>/scripts/study_job.py <book> --next                                  # what is missing, in order
python3 <skill-dir>/scripts/study_job.py <book> gouache --kind style --brief <style.md> # a style option
python3 <skill-dir>/scripts/study_job.py <book> mira --kind character --brief <sheet.md>
python3 <skill-dir>/scripts/study_job.py <book> lineup --kind lineup --brief <lineup.md> --input character:mira:artbook/characters/mira.png
python3 <skill-dir>/scripts/study_job.py <book> cover --kind cover --brief <cover.md>
```

A style option needs no chosen style; every other kind uses the chosen style (or
`--style` to compare options) with its prompt text and study image. Each job is frozen
in `artbook/studies/<id>/attempts/vNN/` and runs and is recorded like a scene. The
owner decides each kind: the style choice in Studio, the sheets and line-up in the cast
approval, place and prop cards on the board, the cover with the book. Without an image
backend, `--next` is where a text-only run stops: it lists the first missing study and
what it needs.

Fix a wrong image at its source: correct the world register, the character
register or the spec, then recompose. Edit a composed prompt by hand only for a
one-off experiment, and note it in the attempt folder.

## Generate and record

Use the [image generation stage](../story-imagegen/SKILL.md) to run the plan with
the backend that fits the current agent. It runs [plan_renders.py](scripts/plan_renders.py)
first and calls the generator only for `ready` jobs. Resolve an unknown submission
through its existing request before retrying.

Each receipt records the exact prompt, model settings and the specific input
versions. Use only the visible subjects' references for a scene. For multiple
requested candidates, use distinct compositions with separate prompts and calls.
Reserve space for separately typeset text when specified.

If the tool cannot accept a key reference, flag the limitation before treating the result as ready. If generation is unavailable, leave the prompts and mark the scenes awaiting render. Use an existing result for identical inputs unless a new candidate was requested. If a call's outcome is unknown, check for a result before retrying. Link a redraw to the issue it addresses and keep candidates available for comparison.
