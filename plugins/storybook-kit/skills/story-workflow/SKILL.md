---
name: story-workflow
description: Run or resume a spec-driven illustrated story project, including a picture book, personal story, or illustrated manuscript, from the first idea through a confirmed brief, an approved manuscript, translations and illustrations.
---

# Storybook Kit workflow

## At a glance

- **Needs:** a book folder (`library/<book-id>/`) or the owner's idea.
- **Stop when:**
  - `story_check.py status <book>` names a stage that is not done: go to that stage's skill first (the table below).
  - the owner has not decided something only the owner decides (brief, concept, text, cast, style, release).
- **Leaves:** the book at its next stage, and a release built with the [release procedure](references/release.md).

Use the [project format](references/project.md). Start each new book in `library/<book-id>/` under the selected workspace, unless the user supplies a project directory. Create `project.json` immediately and report the path. Fill the [catalog fields](references/catalog.md) `genre`, `age` and `language` from the confirmed brief. Add `summary` once a manuscript exists and revise it whenever the current manuscript changes the story. Store the brief, research, plans, manuscript, checks, art book, references, scene specs, attempts, and exports inside that book folder. Keep the manifest’s artifact links current as files appear. On resumption, run `python3 <skill-dir>/../story-write/scripts/story_check.py status library/<book-id>`: it lists each stage (brief, research, plan, write, approve, translate, cast, illustrate) as done, open, missing or skipped and prints the next step; then read the files it names. Work in the reader's language and stop at the scope requested.

`<skill-dir>` is the folder that holds this SKILL.md. The Kit's scripts need Python 3.11 or newer (`python3 --version`); on an older one they stop with a message naming a newer interpreter to use (on macOS, `/usr/bin/python3` is 3.9: use `/opt/homebrew/bin/python3` or `uv run --python 3.11 python`).

A book in several languages is one book folder with [translations](references/project.md#translations), never one book per language.

## Resume decisions

`story_check.py status` prints the first stage that is not done; act on it:

| Status says | Do |
| --- | --- |
| brief `missing` / `open` | [story-brief](../story-brief/SKILL.md): ask, then confirm a new version |
| research `missing` | [story-research](../story-research/SKILL.md) for each real place |
| plan `missing` | [story-plan](../story-plan/SKILL.md): concepts, the owner's choice, the outline |
| write `unchecked` / `failing` | [story-write](../story-write/SKILL.md): `story_check.py report --write`, revise |
| approve `missing` / `stale` | [story-approve](../story-approve/SKILL.md): show the full current text |
| translate `open` | [story-translate](../story-translate/SKILL.md) for the listed languages |
| cast `missing` / `stale` / `unconfirmed` | [story-artbook](../story-artbook/SKILL.md#cast-turnarounds-and-line-up); `study_job.py <book> --next` lists the missing studies |
| illustrate `not started` / `started` | [story-render](../story-render/SKILL.md), then [story-imagegen](../story-imagegen/SKILL.md) |
| every stage done | [story-review](../story-review/SKILL.md) and the [release procedure](references/release.md) |
| `legacy` | [Books made before the story pipeline](#books-made-before-the-story-pipeline) |

## Story stages

1. [Brief](../story-brief/SKILL.md): ask the owner every open point (reader and age, occasion, read-aloud time, genre, setting, plot type, real places and people, the full cast, whether anyone is drawn from photos, companions, franchise requests, tone, things to avoid, languages and names per language, style source) and record a confirmed `brief/vNN.md`. Never assume an unknown point.
2. [Research](../story-research/SKILL.md) every real place in the brief into `references/setting-vNN.md` before writing.
3. [Plan](../story-plan/SKILL.md): two or three concepts for the owner to choose or merge, then a beat sheet with scenes, pages and the read-aloud word budget.
4. [Write](../story-write/SKILL.md) the manuscript from the beat sheet, self-review it against the [story rules](../story-write/references/story-rules.md) with a scored report, and revise until every `must` rule passes.
5. [Approve](../story-approve/SKILL.md): show the owner the full text and record `manuscript_approval`. **No illustration stage starts before the current manuscript is approved.**
6. [Translate](../story-translate/SKILL.md) into the brief's other languages as translations of the same book, check them and record their approval.

For a manuscript the owner supplied, keep stage 1 short (reader, languages, cast and likeness, style source, what to illustrate), skip stages 2-4 unless an adaptation was requested, and still record the owner's approval of the text to be illustrated.

### Books made before the story pipeline

A book from before v0.8.0 has no `brief/vNN.md` (often `artifacts.brief` points at `story.md`) and no `manuscript_approval`, and may already have renders; `story_check.py status` reports it as `legacy`. Before any new render:

1. Write `brief/v01.md` from `story.md`, the chat history and the current text, ask the owner what it does not answer (always the cast and the likeness), and confirm it as a new version.
2. Skip research and planning unless the text is going to change; then research the place and plan the change as for a new book.
3. Run the self-review on the current manuscript and show the owner the full text for [approval](../story-approve/SKILL.md). Renders made before this approval are kept but listed by the audit; any scene whose text changes is redrawn after the approval.

### Changing the cast or the likeness of real people

Adding or removing a person (Mum joins the hike), or deciding that the characters should look like the family, is a change to the story, not only to the pictures:

1. A new brief version with the new Cast and Likeness; the photos stay where the owner keeps them, outside the book and any repository.
2. The text changes go through [write](../story-write/SKILL.md) (self-review, story rule R24) and [approval](../story-approve/SKILL.md) again.
3. New [turnaround sheets and a height line-up](../story-artbook/SKILL.md#cast-turnarounds-and-line-up), approved by the owner with `approval.py record --cast --neutral-confirmed`.
4. Only then redraw the scenes that show the changed people.

## Illustration stages

7. [Anchor scenes](../story-write/SKILL.md#anchor-scenes-after-approval): register the characters and link their states throughout the manuscript, and record places, props and time of day in the [world register](references/world.md).
8. [Find references](../story-references/SKILL.md) for the visual direction and the characters in the register.
9. [Build an art book](../story-artbook/SKILL.md) to establish visual examples, subject states, and scene criteria. The cast comes first: a turnaround sheet per character and a height line-up made from them, approved by the owner (`approval.py record --cast --neutral-confirmed`) **before any scene is rendered**.
10. [Render](../story-render/SKILL.md) to compose prompts and jobs from the project files, and [generate images](../story-imagegen/SKILL.md) with the backend the current agent can use.
11. [Review](../story-review/SKILL.md) to check candidates, track open issues, and assemble a book if requested. Every deliverable follows the one [release procedure](references/release.md): `audit_project.py --release`, then `build_edition.py --release`.

Read each stage's instructions before performing it. Before stage 7, check the gate with `python3 <skill-dir>/../story-approve/scripts/approval.py check library/<book-id>` (every language the brief asks for, unless deferred) from [story-approve](../story-approve/SKILL.md#3-the-gate); before the first scene render, also `approval.py check --cast`. Before rendering the full series, review the art book’s visual board and representative study. Record the chosen direction and study version. The style comes from the brief's Style reference: show the board and wait for the owner's choice unless the owner explicitly left it to you. Each scene still needs a usable text anchor and its specific visual references.

For revisions, find scenes linked to the changed input and mark uncertain matches for review. Keep the current accepted frame in the book while evaluating its replacement. A change to the story's words goes back through self-review and approval before scenes are redrawn.

After a book is finished or abandoned, a [retrospective](../story-retro/SKILL.md) checks these stages for what went wrong.
