---
name: story-workflow
description: Run or resume a spec-driven illustrated story project, including a picture book, personal story, or illustrated manuscript, from the first idea through a confirmed brief, an approved manuscript, translations and illustrations.
---

# Storybook Kit workflow

Use the [project format](references/project.md). Start each new book in `library/<book-id>/` under the selected workspace, unless the user supplies a project directory. Create `project.json` immediately and report the path. Fill the [catalog fields](references/catalog.md) `genre`, `age` and `language` from the confirmed brief. Add `summary` once a manuscript exists and revise it whenever the current manuscript changes the story. Store the brief, research, plans, manuscript, checks, art book, references, scene specs, attempts, and exports inside that book folder. Keep the manifest’s artifact links current as files appear. On resumption, read the current files and identify the next stage. Work in the reader's language and stop at the scope requested.

A book in several languages is one book folder with [translations](references/project.md#translations), never one book per language.

## Story stages

1. [Brief](../story-brief/SKILL.md): ask the owner every open point (reader and age, occasion, read-aloud time, genre, setting, plot type, real places and people, companions, franchise requests, tone, things to avoid, languages, names, style source) and record a confirmed `brief/vNN.md`. Never assume an unknown point.
2. [Research](../story-research/SKILL.md) every real place in the brief into `references/setting-vNN.md` before writing.
3. [Plan](../story-plan/SKILL.md): two or three concepts for the owner to choose or merge, then a beat sheet with scenes, pages and the read-aloud word budget.
4. [Write](../story-write/SKILL.md) the manuscript from the beat sheet, self-review it against the [story rules](../story-write/references/story-rules.md) with a scored report, and revise until every `must` rule passes.
5. [Approve](../story-approve/SKILL.md): show the owner the full text and record `manuscript_approval`. **No illustration stage starts before the current manuscript is approved.**
6. [Translate](../story-translate/SKILL.md) into the brief's other languages as translations of the same book, check them and record their approval.

For an existing manuscript, keep stage 1 short (reader, languages, style source, what to illustrate), skip stages 2-4 unless an adaptation was requested, and still record the owner's approval of the text to be illustrated.

## Illustration stages

7. [Anchor scenes](../story-write/SKILL.md#anchor-scenes-after-approval): register the characters and link their states throughout the manuscript, and record places, props and time of day in the [world register](references/world.md).
8. [Find references](../story-references/SKILL.md) for the visual direction and the characters in the register.
9. [Build an art book](../story-artbook/SKILL.md) to establish visual examples, subject states, and scene criteria.
10. [Render](../story-render/SKILL.md) to compose prompts and jobs from the project files, and [generate images](../story-imagegen/SKILL.md) with the backend the current agent can use.
11. [Review](../story-review/SKILL.md) to check candidates, track open issues, and assemble a book if requested. Run the audit with `--require-approval` before publishing.

Read each stage's instructions before performing it. Before stage 7, check the gate with `approval.py check --primary` from [story-approve](../story-approve/SKILL.md#3-the-gate). Before rendering the full series, review the art book’s visual board and representative study. Record the chosen direction and study version. The style comes from the brief's Style reference: show the board and wait for the owner's choice unless the owner explicitly left it to you. Each scene still needs a usable text anchor and its specific visual references.

For revisions, find scenes linked to the changed input and mark uncertain matches for review. Keep the current accepted frame in the book while evaluating its replacement. A change to the story's words goes back through self-review and approval before scenes are redrawn.

After a book is finished or abandoned, a [retrospective](../story-retro/SKILL.md) checks these stages for what went wrong.
