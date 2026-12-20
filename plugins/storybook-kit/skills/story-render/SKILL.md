---
name: story-render
description: Render story illustrations from scene specs and an art book. Use for candidate compositions or a targeted redraw.
---

# Render illustrations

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

It reads the scene spec's `## Render brief`, `## Must show` and `## Must not show`
sections, the visible characters and states from the [character register](../story-workflow/references/characters.md),
the time of day and the current state of every place, prop and condition from the
world register, and the selected style card's study image and `prompt` text. It
writes `scenes/<S>/attempts/vNN/prompt.md`, `checks.json` and `style.json`, and
adds the job with its ordered reference inputs to `renders/plan.json`.

The composed prompt spells out what a generator otherwise invents: subjects that
do not exist yet or any more, how a changed place looks if it shows up in the
background, what a window shows at night, no extra characters and no duplicated
buildings. An unchanged composition reuses the previous attempt folder.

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
