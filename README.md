# Storybook Kit

**From idea to illustrated story.**

Storybook Kit is a Codex plugin for writing and illustrating short stories, personal memories, and books. Start with an idea or bring a manuscript. Keep the text, visual references, and criteria for each scene together so you can revise a scene without starting the book over.

## Install

```sh
codex plugin marketplace add zifter/storybook-kit
codex plugin add storybook-kit@storybook-kit
```

Open a new Codex session and select the `story-workflow` skill from Storybook Kit. For local development, run `codex plugin marketplace add .` from the checkout instead of adding the GitHub source.

The local build and audit commands require Python 3.11 or newer.

## Try it

> Use Storybook Kit to write a four-spread picture book for a six-year-old. A tram conductor loses his last ticket on a rainy night. Draft the story and scene specs first. Then show me two visual treatments of the same scene before illustrating the book.

You can also start with an existing chapter and ask for illustration placements while preserving its wording. Each skill can run independently.

| Skill | Output |
| --- | --- |
| [Story workflow](plugins/storybook-kit/skills/story-workflow/SKILL.md) | Starts or resumes a project at the right stage. |
| [Write](plugins/storybook-kit/skills/story-write/SKILL.md) | A manuscript and scene briefs anchored to the text. |
| [Find references](plugins/storybook-kit/skills/story-references/SKILL.md) | A register of visual references, roles, and sources. |
| [Build an art book](plugins/storybook-kit/skills/story-artbook/SKILL.md) | Character and location studies, a visual direction, and criteria for each scene. |
| [Render](plugins/storybook-kit/skills/story-render/SKILL.md) | Prompts and render jobs composed from the registers, the spec and the selected style. |
| [Generate images](plugins/storybook-kit/skills/story-imagegen/SKILL.md) | Images from the generator the current agent can reach (Codex, Codex CLI from Claude Code, OpenAI API, a custom command), with a receipt per call. |
| [Review](plugins/storybook-kit/skills/story-review/SKILL.md) | Checks against the scene brief, selected illustrations, and assembly when requested. |

## How it works

The workflow creates `library/<book-id>/project.json` and keeps each book’s working files
in that folder. Storybook Studio can open the same `library/` directory and
list drafts alongside finished editions. See [library discovery](plugins/storybook-kit/skills/story-workflow/references/project.md#library-discovery).

Before rendering the series, review actual references and a representative scene study at reading size and as a thumbnail. In review, look at frames side by side in reading order to catch changes in faces, props, setting and visual density.

A scene ID stays attached to the same moment when its place in the manuscript changes. For example, a new shot between S02 and S03 can be S12. Reading order is recorded separately.

For an offline HTML edition with `data-scene` figures, run the review tool with the intended scene order and an optional contact-sheet output:

```sh
python3 plugins/storybook-kit/skills/story-review/scripts/review_html.py book.html \
  --order S01 S02 S12 S03 --contact-sheet contact-sheet.html
```


The manuscript and the art book give each scene a specification. For example, a yellow ticket is visible in the window frame on the first spread and blows outside on the second. The renderer uses the same character references for both. The review checks that each image shows the ticket at the right point in the action and preserves the conductor's recognizable features.

When the selected style changes, the [style dependency check](plugins/storybook-kit/skills/story-workflow/references/style-dependencies.md) lists affected visual assets by ID.

If a selected reference changes, the recorded inputs show which scenes need review. The [project format](plugins/storybook-kit/skills/story-workflow/references/project.md) tracks the current manuscript, art book, and selected images in plain files.

Besides the characters, a [world register](plugins/storybook-kit/skills/story-workflow/references/world.md) tracks places, props and the time of day of every scene. The prompt composer turns it into explicit constraints, so a house that the wolf blew down in an earlier scene does not reappear intact in the background of a later one.

Storybook Kit uses the image generator available in the host session. Codex uses its built-in tool. Claude Code and other agents without one can drive the Codex CLI, the OpenAI Images API or any local command through [generate.py](plugins/storybook-kit/skills/story-imagegen/SKILL.md). Without any generator, it still produces story drafts, scene specs, and prompts ready for rendering.

```sh
python3 plugins/storybook-kit/skills/story-render/scripts/compose_prompt.py library/<book-id>
python3 plugins/storybook-kit/skills/story-imagegen/scripts/generate.py library/<book-id> \
  --backend codex-cli --limit 12 --jobs 4
python3 plugins/storybook-kit/skills/story-review/scripts/contact_sheet.py library/<book-id> \
  --candidates --output review-sheet.jpg
```

The workflow draws on the scene and reference model developed for Pagecraft and on [storybook-generator](https://github.com/weaiw/storybook-generator-skill) and [draw-a-picturebook](https://github.com/unliftedq/skills/tree/main/skills/draw-a-picturebook).

## Verify a book

Run the audit from the Kit checkout. It reports unresolved cast links, scene
coverage, missing visual references, malformed catalog fields and exact image copies.

```sh
python3 plugins/storybook-kit/skills/story-review/scripts/audit_project.py library/<book-id>
```

Before publishing a book to a catalog such as Libra, add `--require-catalog`. It requires
the [catalog fields](plugins/storybook-kit/skills/story-workflow/references/catalog.md)
`genre`, `age`, `language` and `summary` in `project.json` and a raster `cover`.
A book read in several languages keeps one folder: the
[translations](plugins/storybook-kit/skills/story-workflow/references/project.md#translations)
list adds a title, summary and manuscript per language that share the same
scenes and illustrations, and the audit checks every language.

For scene-based manuscripts, create a new offline edition from the manifest's
active manuscript and selected images:

```sh
python3 plugins/storybook-kit/skills/story-review/scripts/build_edition.py library/<book-id> \
  --output library/<book-id>/index-v02.html
```

For a website that loads images separately, build a folder instead. It contains
`edition.json` (scene order, text, image paths and pixel sizes), `index.html` and
`images/`:

```sh
python3 plugins/storybook-kit/skills/story-review/scripts/build_edition.py library/<book-id> \
  --external-assets --output library/<book-id>/editions/v03
```

For a book with translations the same directory also gets `edition.<lang>.json` and
`index.<lang>.html` per language, all pointing at the one `images/` folder.

Run local regressions with `python3 -B -m unittest discover -s tests -v`.
Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) under `openspec/`.
