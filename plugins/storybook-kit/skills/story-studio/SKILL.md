---
name: story-studio
description: Open Storybook Studio, the local web app for viewing and reviewing a library of Storybook Kit books (manuscripts, art book, render variants, translations, editions). Use when the user asks to open or start Studio, to look at a book, to compare or pick render variants, or to leave review comments in a browser.
---

# Storybook Studio

Studio is the Kit's visualisation and debugging tool. It reads a library folder (one
subfolder per book with a `project.json`) in place and shows each book's manuscript,
plan, references, art-book board, characters, render variants and editions. What the
user does there is written back to the book in the Kit's own formats, so the next
stage picks it up:

| Action in Studio | Written to |
| --- | --- |
| Comment on a book, a text passage, a scene or a render variant | `studio/comments.json` |
| Edit a paragraph of the brief, manuscript, references or guidelines | a new version next to the file (`v02.md`, `v02.ru.md`) and its pointer in `project.json` |
| Select a style or comment on an art-book card | `artbook/reviews/<board-version>.json` |
| Select a render variant of a scene | the scene's `selected` in the render inventory |

What Studio shows, for the owner and for you:

- `/storybook/<book-id>`: the overview. The stage and next step, the brief, the
  owner's text approval and self-check per language, whether each built edition has
  the same words as the current manuscript, the cast approval with the turnaround and
  expression sheets and the height line-up, the chosen style, and the audit with and
  without `--require-approval`. `/storybook/<book-id>/api/review` and `/api/audit`
  return the same as JSON. Studio only reports approvals; record them with
  [story-approve](../story-approve/SKILL.md) when the owner gives them.
- `/storybook/<book-id>/versions?lang=<tag>`: every manuscript version of a language,
  marked current, approved and built, and a scene-by-scene comparison
  (`&from=edition` compares the built edition with the current text).
- `/storybook/<book-id>/scenes/<S01>`: the spec, every attempt and two images side by
  side; `/scenes/<S01>/attempts/<v02>` is one receipt with its inputs and checks.
- `/storybook/<book-id>/characters`: the cast, with the line-up first.

See [Review and editing in Storybook Studio](../story-workflow/references/project.md#review-and-editing-in-storybook-studio)
for the exact formats.

## Start Studio

`<skill-dir>` is the folder that holds this SKILL.md. Studio needs
[uv](https://docs.astral.sh/uv/); its dependencies are pinned in the launcher and
installed by uv on the first run. Start it as a background process from the project
that holds the library:

```sh
uv run <skill-dir>/../../studio/studio.py                      # ./library
uv run <skill-dir>/../../studio/studio.py --library <dir>      # another library
uv run <skill-dir>/../../studio/studio.py --port 8781          # default port 8780 is busy
```

It prints `Storybook Studio: http://127.0.0.1:8780/ (library <dir>)` once it is
ready. Give the user that address and the book's page,
`http://127.0.0.1:8780/storybook/<book-id>`. Studio listens on 127.0.0.1 only and has
no authentication: never expose or forward the port. If the launcher reports that the
port is in use, Studio may already be running for this library; check
`http://127.0.0.1:8780/api/health`, which names the library it serves.

## After the user has reviewed

Studio changes only the files in the table above. Read them before the next stage:

- Comments: apply them by `artifact` and `scene`; a comment whose `artifact` is a
  receipt (`renders/<job>/attempts/vNN.json`) is feedback on that render variant.
- A new manuscript version: recheck scene anchors before rendering.
- A new variant selection: rebuild the edition with `build_edition.py` when the user
  asks for it; existing editions are not changed.

Stop the background process when the user is done.
