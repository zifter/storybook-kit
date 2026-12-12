---
name: story-workflow
description: Run or resume a spec-driven illustrated story project, including a picture book, personal story, or illustrated manuscript.
---

# Storybook Kit workflow

Use the [project format](references/project.md). Start each new book in `library/<book-id>/` under the selected workspace, unless the user supplies a project directory. Create `project.json` immediately and report the path. Fill the [catalog fields](references/catalog.md) `genre`, `age` and `language` from the brief when you create it; infer them when the brief is clear and ask only if the reader's age or the book's language is unknown. Add `summary` once a manuscript exists and revise it whenever the current manuscript changes the story. Store the manuscript, art book, references, scene specs, attempts, and exports inside that book folder. Keep the manifest’s artifact links current as files appear. On resumption, read the current files and identify the next stage. Work in the reader's language and stop at the scope requested.

1. [Write](../story-write/SKILL.md) to produce the manuscript, anchor scenes, register the characters and link their states throughout the manuscript, and record places, props and time of day in the [world register](references/world.md).
2. [Find references](../story-references/SKILL.md) for the visual direction and the characters in the register.
3. [Build an art book](../story-artbook/SKILL.md) to establish visual examples, subject states, and scene criteria.
4. [Render](../story-render/SKILL.md) to compose prompts and jobs from the project files, and [generate images](../story-imagegen/SKILL.md) with the backend the current agent can use.
5. [Review](../story-review/SKILL.md) to check candidates, track open issues, and assemble a book if requested.

Read each stage's instructions before performing it. Before rendering the full series, review the art book’s visual board and representative study. Record the chosen direction and study version. Show the board and wait when the user has reserved that choice. Otherwise choose within the brief and keep moving. Each scene still needs a usable text anchor and its specific visual references.

For revisions, find scenes linked to the changed input and mark uncertain matches for review. Keep the current accepted frame in the book while evaluating its replacement.
