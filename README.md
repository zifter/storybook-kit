# Storybook Kit

**From idea to illustrated story.**

Storybook Kit is a Codex and Claude Code plugin for writing and illustrating short stories, personal memories, and books. Start with an idea or bring a manuscript. Keep the text, visual references, and criteria for each scene together so you can revise a scene without starting the book over.

## Install

Codex:

```sh
codex plugin marketplace add zifter/storybook-kit
codex plugin add storybook-kit@storybook-kit
```

Open a new Codex session and select the `story-workflow` skill from Storybook Kit.

Claude Code:

```text
/plugin marketplace add zifter/storybook-kit
/plugin install storybook-kit@storybook-kit
```

or in one step on Claude Code 2.1.275 or later:

```text
/plugin install storybook-kit --marketplace zifter/storybook-kit
```

From a shell, the same is `claude plugin marketplace add zifter/storybook-kit` and
`claude plugin install storybook-kit@storybook-kit` (add `--scope project` to both to
record them in the project's `.claude/settings.json`). Restart the session; the fourteen
`story-*` skills appear under the `storybook-kit` plugin.

For local development, add the checkout instead of the GitHub source:
`codex plugin marketplace add ./` or `claude plugin marketplace add ./` (with the slash: a bare
`.` is not read as a local path by Claude Code).

The scripts need Python 3.11 or newer and only the standard library (Pillow is
optional, for contact sheets). Check with `python3 --version`: on an older Python
every script stops with a message instead of a traceback. On macOS `/usr/bin/python3`
is 3.9; use `/opt/homebrew/bin/python3` or `uv run --python 3.11 python <script>`. Inside the skills, scripts are named
`<skill-dir>/scripts/<name>.py`, where `<skill-dir>` is the folder that holds the
skill's `SKILL.md` (in an installed plugin, the host's plugin cache). Run them from
the workspace that holds the books; nothing assumes a Kit checkout as the working
directory.

## Try it

> Use Storybook Kit to write a four-spread picture book for a six-year-old. A tram conductor loses his last ticket on a rainy night. Draft the story and scene specs first. Then show me two visual treatments of the same scene before illustrating the book.

The Kit first asks what it does not know yet (who reads it and when, how long, the plot type, who is in the story and whether anyone should look like a real person, the languages, the style source), proposes two or three concepts, writes and self-checks the text, and shows it to you for approval before any picture is made. See [Write the story](#write-the-story).

You can also start with an existing chapter and ask for illustration placements while preserving its wording. Each skill can run independently.

| Skill | Output |
| --- | --- |
| [Story workflow](plugins/storybook-kit/skills/story-workflow/SKILL.md) | Starts or resumes a project at the right stage. |
| [Brief](plugins/storybook-kit/skills/story-brief/SKILL.md) | A confirmed brief: reader, occasion, read-aloud time, genre, plot type, places, people, the full cast and likeness, languages, names, style source. |
| [Research a setting](plugins/storybook-kit/skills/story-research/SKILL.md) | Facts of a real place (terrain, plants, landmarks, light) before writing. |
| [Plan](plugins/storybook-kit/skills/story-plan/SKILL.md) | Two or three concepts to choose from, then a beat sheet with pages and word budget. |
| [Write](plugins/storybook-kit/skills/story-write/SKILL.md) | A manuscript self-checked against the story rules with a scored report, and scene briefs anchored to the text. |
| [Approve](plugins/storybook-kit/skills/story-approve/SKILL.md) | The owner's approval of the full text, recorded in `project.json`; the gate before any illustration. |
| [Translate](plugins/storybook-kit/skills/story-translate/SKILL.md) | Translations of the same book, checked for scenes, names, rhythm and length. |
| [Find references](plugins/storybook-kit/skills/story-references/SKILL.md) | A register of visual references, roles, and sources. |
| [Build an art book](plugins/storybook-kit/skills/story-artbook/SKILL.md) | Character turnaround sheets and a height line-up approved before any scene, location studies, a visual direction, and criteria for each scene. |
| [Render](plugins/storybook-kit/skills/story-render/SKILL.md) | Prompts and render jobs composed from the registers, the spec and the selected style. |
| [Generate images](plugins/storybook-kit/skills/story-imagegen/SKILL.md) | Images from the generator the current agent can reach (Codex, Codex CLI from Claude Code, OpenAI API, a custom command), with a receipt per call. |
| [Review](plugins/storybook-kit/skills/story-review/SKILL.md) | Checks against the scene brief, selected illustrations, and assembly when requested. |
| [Storybook Studio](plugins/storybook-kit/skills/story-studio/SKILL.md) | A local web app to read, compare and review every book in a library. |
| [Retrospective](plugins/storybook-kit/skills/story-retro/SKILL.md) | After a book is finished or abandoned: what went wrong by stage, its cost, and proposed changes to the Kit's skills. |

## Write the story

A new story goes through six stages before any illustration, each recorded in the
book folder:

1. **Brief** (`brief/vNN.md`): the agent asks every open point (who it is for, name
   and age; the occasion, such as a bedtime read-aloud; the read-aloud time; genre,
   setting and plot type; real places and people; the full cast; whether anyone is
   drawn from the owner's photos, which stay private and outside the book; companions;
   tone; things to avoid; languages and each name's form per language; the style
   source) and records the answers as a confirmed brief. Unknown points are asked,
   never assumed ("maybe Mum" is not an answer). Several languages are one book with
   translations.
2. **Research** (`references/setting-vNN.md`): a real trail, city or beach is
   identified with the owner (several places can share a name) and researched
   (terrain, plants, landmarks, light) before a line is written.
3. **Plan** (`plan/concepts-vNN.md`, `plan/outline-vNN.md`): two or three pitches to
   choose or merge, then a beat sheet with scenes, pages and the word budget. Names
   invented here go into a new brief version.
4. **Write and self-review** (`manuscript/vNN.md`, `checks/`): the draft is checked
   against 26 [story rules](plugins/storybook-kit/skills/story-write/references/story-rules.md):
   the brief's plot type, age-appropriate words and sentences, a child hero who
   chooses and solves, progress beats for a journey, read-aloud rhythm with dialogue
   and a refrain, no real fear, a kind resolution, a calm landing at bedtime, the
   researched setting, original characters (an original creature when someone asks
   for a Pokémon), public-domain sources for retellings, a visible action in every
   scene, consistent names and facts, the cast from the brief, and the target length
   (a `must` failure only beyond a 20% margin; the owner can keep a longer text with
   a recorded override).
5. **Approve**: the owner reads the full text; the approval is recorded in
   `project.json` and every illustration stage checks it first.
6. **Translate** (`manuscript/vNN.<lang>.md`): the same scenes, names, rhythm and
   length in each other language, read side by side with the primary in a bilingual
   review (meaning, facts, names, boundaries, rhythm, landing), checked and approved.
   A translation's approval goes stale when the primary's words change.

Illustration starts with the cast: a turnaround sheet per character (front,
three-quarter both sides, profile, back, face close-up) drawn with a neutral face, an
expression sheet per main character (eight to ten emotions) and a height line-up made
from them, approved by the owner (`approval.py record --cast --neutral-confirmed`)
before any scene is drawn. Every scene spec then gives each visible character the
emotion and body language of that moment. The prompt composer attaches the
turnaround sheet for identity only, the expression sheet with the row of that
emotion, and a FACES AND BODY block with the emotions and, when the scene puts a
character's hands to work, a distinct left and right hand. The audit's `emotions`
section flags a book where one expression family fills most scenes.

Every selected illustration then gets a **fresh-eyes review**: another agent session
than the one that drew it describes each face (brows, gaze, mouth, tilt) and each
hand (fingers, left or right, palm or back, mirrored copy) before it reads the plan,
then compares, and `review_record.py` writes `vNN.review.json` next to the receipt.
The release check fails on a missing or failed review, a review from the generating
session, or one character's face repeated across scenes.
A likeness from the owner's photos goes into those sheets; the photos themselves are
never copied into the book.

The scripts measure what can be measured:

```sh
# Where is this book, and what is next? (also for books made before v0.8.0)
python3 plugins/storybook-kit/skills/story-write/scripts/story_check.py status library/<book-id>
# Word range for a 5-7 minute read-aloud in English and Russian
python3 plugins/storybook-kit/skills/story-write/scripts/story_check.py target --minutes 5-7 --language en ru
# Is the brief complete and confirmed?
python3 plugins/storybook-kit/skills/story-write/scripts/story_check.py brief library/<book-id>
# Scored rules checklist: words, read-aloud minutes, rules passed and failed
python3 plugins/storybook-kit/skills/story-write/scripts/story_check.py report library/<book-id> --write
# Setting research of a real place: sections, sources, what is not there
python3 plugins/storybook-kit/skills/story-write/scripts/story_check.py setting library/<book-id>
# Translation: scenes, word count, read-aloud ratio, names
python3 plugins/storybook-kit/skills/story-write/scripts/story_check.py translation library/<book-id> --language ru
# Record and check the owner's approval
python3 plugins/storybook-kit/skills/story-approve/scripts/approval.py record library/<book-id> --by owner
python3 plugins/storybook-kit/skills/story-approve/scripts/approval.py check library/<book-id> --primary
# Record and check the owner's approval of the turnaround sheets and the line-up
python3 plugins/storybook-kit/skills/story-approve/scripts/approval.py record library/<book-id> --cast --neutral-confirmed --by owner
python3 plugins/storybook-kit/skills/story-approve/scripts/approval.py check library/<book-id> --cast
# Fresh-eyes review of a scene image, in another session than the generator's
python3 plugins/storybook-kit/skills/story-review/scripts/review_record.py start library/<book-id> S04 --session <reviewer-session>
python3 plugins/storybook-kit/skills/story-review/scripts/review_record.py compare library/<book-id> S04
python3 plugins/storybook-kit/skills/story-review/scripts/review_record.py check library/<book-id> --quiet
```

The `report` reads the agent's verdicts for the rules a script cannot judge (does
the hero solve the problem, is the ending calm) from
`checks/manuscript-vNN.review.json` and exits 1 while any `must` rule fails. The
read-aloud pace is set for a parent reading to a child of about five (105 Russian or
130 English words a minute); the brief's `Read-aloud pace` replaces it with the
owner's measured pace. The approval stores a hash of the read-aloud words, so any
later change to the text, including an edit in Studio, makes it stale.

## How it works

The workflow creates `library/<book-id>/project.json` and keeps each book’s working files
in that folder. [Storybook Studio](#storybook-studio) opens the same `library/` directory and
lists drafts alongside finished editions. See [library discovery](plugins/storybook-kit/skills/story-workflow/references/project.md#library-discovery).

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

Before the first scene, the art book's own images (style options, turnaround sheets,
the line-up, place and prop cards, the cover) are planned with `study_job.py`; its
`--next` lists the first missing study, which is where a text-only run stops. Each
composition is frozen in its own attempt folder, a dry run shows the backend's
effective model, size and quality, and a result made by another backend is reported as
`other_backend` instead of being reused or paid for again. Images from a host's own
tool are recorded with `record_attempt.py --begin`, then `--receipt vNN --image`.

```sh
python3 plugins/storybook-kit/skills/story-render/scripts/study_job.py library/<book-id> --next
python3 plugins/storybook-kit/skills/story-render/scripts/compose_prompt.py library/<book-id>
python3 plugins/storybook-kit/skills/story-imagegen/scripts/generate.py library/<book-id> \
  --backend codex-cli --limit 12 --jobs 4
python3 plugins/storybook-kit/skills/story-review/scripts/contact_sheet.py library/<book-id> \
  --candidates --output review-sheet.jpg
```

The workflow draws on the scene and reference model developed for Pagecraft and on [storybook-generator](https://github.com/weaiw/storybook-generator-skill) and [draw-a-picturebook](https://github.com/unliftedq/skills/tree/main/skills/draw-a-picturebook).

## Storybook Studio

Studio is the Kit's visualisation and debugging tool for the book-making process: a
local web app over a library folder. It shows each book's manuscript, brief, references
and guidelines, the art-book board, the cast, every render variant of each scene and
the editions, in every language of the book. What it shows:

- **Book overview**: the stage and next step (`story_check.py status`), the brief, the
  owner's text approval and self-check per language, whether each built edition has the
  same words as the current manuscript, the cast approval, the character and expression
  sheets, the chosen style, and the project audit next to the publishing check
  (`--require-approval`), each with a link to its evidence. Studio never records an
  approval; the owner gives it in the [story-approve](plugins/storybook-kit/skills/story-approve/SKILL.md) workflow.
- **Current manuscript and built edition** are labelled with their file, language and
  version; when they differ, both say how many scenes differ and link to the comparison.
- **Versions and changes**: every numbered manuscript version per language with
  current, approved and built markers, earlier versions read-only, and a scene-by-scene
  comparison of any two versions or of a version and the built edition.
- **Render variants**: per scene, the spec stays in view next to a strip of every
  attempt and two images side by side (the selected one first); each attempt has a
  receipt page with its status, inputs, checks and the full record.
- **Cast**: turnaround sheets, expression sheets and the height line-up together, each
  with its place in the cast approval and earlier review notes.
- **Built edition**: in Studio, or *Open separately* as a standalone page whose separate
  image files load through Studio; the contact sheet shows the selected scenes in
  reading order and a single-image sheet as a whole. With an external-assets edition,
  every language reads that one build; a separate preview is shown only as a *Draft
  preview*.
- **Sized previews**: thumbnails and comparison images are resized copies cached
  outside the book (each links to its original), so a page of attempts does not load
  every full-size image.
- **Art book and cast** read the board and the register with the same schema as the
  audit and the prompt composer, including place and prop cards.
- Every page has a language, one main landmark and a heading, labelled controls and
  links, and text alternatives for images; the test suite checks this on every page of
  the fixture library.

It reads the book folders in place and writes back only in the Kit's own formats:

- **Comments** on the book, a text passage, a scene or a render variant go to
  `studio/comments.json`. Unsent comment text is kept in the browser until it is saved.
- **Edit text** saves a paragraph or a list field of the brief (`- **Tone:** ...`) as a
  new version next to the file (`manuscript/v03.md`, `manuscript/v03.ru.md`) and moves the
  pointer in `project.json`; the editor names the new file and lists what the change
  makes out of date (the brief's confirmation, the self-check, the owner's approval,
  translations, the built edition). The title editor changes the catalog title; the
  reader edition takes its title from the manuscript's first heading.
- **Art book**: the selected style and card comments go to `artbook/reviews/<version>.json`.
- **Render variants**: *Select S01 v02 for the next build* points the scene in the
  render inventory at that receipt's image, so the next `build_edition.py` uses it;
  older attempts and existing editions stay.
- **Languages**: a book with `translations` gets a language switch on the manuscript,
  the reading view and the versions page; the language and the scene in view carry over
  between views.

Studio needs [uv](https://docs.astral.sh/uv/) and Python 3.11+; its dependencies
(FastAPI, uvicorn, markdown-it-py and Pillow for the previews) are pinned in `plugins/storybook-kit/studio/studio.py` (with `studio.py.lock`) and installed
by uv on the first run. It listens on `127.0.0.1` only and has no authentication.

From a checkout of this repository, for a library in the current directory:

```sh
uv run plugins/storybook-kit/studio/studio.py                 # ./library
```

For another project, point it at that project's library (from a Kit checkout or from
the installed plugin folder):

```sh
uv run /path/to/storybook-kit/plugins/storybook-kit/studio/studio.py \
  --library /path/to/ya-place/content/library --port 8780 --open
```

Then open <http://127.0.0.1:8780/>. An agent with the plugin installed starts it when
asked to "open Studio" through the [story-studio](plugins/storybook-kit/skills/story-studio/SKILL.md)
skill.

## Book retrospective

Run a retrospective when a book is finished, when it is abandoned, or when it took
far more rewrites or regenerations than expected. Ask the agent, for example:

> Run a Storybook Kit retrospective on library/trail-hike. My feedback is in notes.md.

The [story-retro](plugins/storybook-kit/skills/story-retro/SKILL.md) skill first
collects what the Kit already stored for the book (versions of the brief, manuscript,
references, art book and scene specs; art-book boards and reviews; render receipts and
selections; Studio comments; the audit; other books in the library that look like a
split translation or share the reader, place or title, such as an abandoned first
attempt) into a JSON timeline with per-stage signals:

```sh
python3 plugins/storybook-kit/skills/story-retro/scripts/retro.py timeline library/<book-id> \
  --notes notes.md
```

It then goes through the stages (intake, story, references, style, characters, image
generation, audit and build, translation) and, for each problem, records what happened
with file paths as evidence, the root cause in the process or a skill, and the cost in
rewrites and regenerations. It writes `library/<book-id>/retro/<date>.md` and a summary
`retro/<date>.json` with a concrete change per root cause: the skill file, the text or
diff to add and the expected effect. It only proposes: no skill, book file or
selection is changed. Take the proposals you agree with into a Kit change.

Validate a summary and compare the retros of a library by stage and by skill:

```sh
python3 plugins/storybook-kit/skills/story-retro/scripts/retro.py check library/<book-id>/retro/<date>.json
python3 plugins/storybook-kit/skills/story-retro/scripts/retro.py aggregate library
```

The [worked example](plugins/storybook-kit/skills/story-retro/references/example/2026-12-20.md)
shows five typical failures: a lullaby written when the owner wanted a hiking
adventure, a generic forest instead of a real trail, a style picked without asking,
images made before the text was approved, and a translation made as a second book.
The [known failure patterns](plugins/storybook-kit/skills/story-retro/references/retro-format.md#known-failure-patterns)
add a franchise creature requested by name, a real-person likeness asked for after
the renders and a first attempt abandoned as another book, and name the story rule
or gate that now prevents each. `retro.py check` also verifies that every evidence
path exists in the book and every proposed file in the Kit.

## Verify a book

Run the audit from a Kit checkout or an installed plugin. It reports unresolved cast links, scene
coverage, missing visual references, malformed catalog fields and exact image copies.

```sh
python3 plugins/storybook-kit/skills/story-review/scripts/audit_project.py library/<book-id>
```

It also reports the `approval` section: a stale or malformed manuscript approval
fails the audit, and `--require-approval` fails on any text the owner has not
approved, on an approved text without a current passing check, and on a language the
brief asks for that has no translation (use it before publishing).
`--require-references` also fails on a link to a missing character card, a scene with
no cast and no reason, and a missing world register. A book without an approval only gets a warning
when render receipts exist, so existing books pass as before. It also warns when the
owner approved over failed rules or with overrides, when renders predate the
approval, and when the approved cast sheets have changed.

It prints a JSON report. A script that only needs the verdict adds `--quiet` (`-q`): it
prints `audit passed: 0 problems` or `audit failed: N problems` and one
`<section>: <problem>` line per problem, with the same exit code (0 passed, 1 failed).
`--json` asks for the full report explicitly; it is the default.

Before publishing a book to a catalog such as Libra, add `--require-catalog`. It requires
the [catalog fields](plugins/storybook-kit/skills/story-workflow/references/catalog.md)
`genre`, `age`, `language` and `summary` in `project.json` and a raster `cover`.
A book read in several languages keeps one folder: the
[translations](plugins/storybook-kit/skills/story-workflow/references/project.md#translations)
list adds a title, summary and manuscript per language that share the same
scenes and illustrations, and the audit checks every language.

Before any deliverable, follow the one
[release procedure](plugins/storybook-kit/skills/story-workflow/references/release.md):
`audit_project.py --release` requires the approvals and the catalog, the scene
emotions (`--require-emotions`), a passing fresh-eyes review of every selected
illustration with no face repeated across scenes (`--require-review`), the primary
language, scenes aligned in every language, a readable illustration for every scene
whose selection matches its receipt, current editions and a folder named by the
project ID; `build_edition.py --release` refuses to write while it fails. A catalog
that publishes books runs `--release --quiet` (not only `--require-catalog`, which
checks no pictures).

```sh
python3 plugins/storybook-kit/skills/story-review/scripts/audit_project.py library/<book-id> --release --quiet
```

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

## Versions and pinning

The release version is `version` in [`plugins/storybook-kit/plugin.json`](plugins/storybook-kit/plugin.json).
The Claude Code manifest repeats it, and a test fails when they or the newest
[CHANGELOG](CHANGELOG.md) entry disagree. Each release is tagged `vX.Y.Z` on `main`
and has a GitHub release with its changelog entry.

Versions follow semantic versioning. Script paths under
`plugins/storybook-kit/skills/*/scripts/`, their flags and their output fields are the
public interface: a new optional flag or field is a minor release, removing or
renaming one is a major release. The book format stays `schema_version` 1 until a
breaking change.

Pin the Kit by tag or by commit:

- Codex: `codex plugin marketplace add zifter/storybook-kit --ref v0.12.0`.
- Claude Code: `claude plugin marketplace add zifter/storybook-kit#v0.12.0` (it records
  `"ref": "v0.12.0"` in the marketplace source; see the ya-place example below). To move
  to a new release, change the ref and run `claude plugin marketplace update storybook-kit`.
- Code that runs the scripts: keep a lock file with the repository, tag and commit and
  check out that commit, as Libra does with `publish/kit.lock.json`:

  ```sh
  git clone --quiet https://github.com/zifter/storybook-kit "$KIT_DIR"
  git -C "$KIT_DIR" checkout --quiet v0.12.0   # or the commit from the lock file
  python3 "$KIT_DIR/plugins/storybook-kit/skills/story-review/scripts/audit_project.py" library/<book-id>
  ```

  Resolve a tag to its commit with `git ls-remote https://github.com/zifter/storybook-kit refs/tags/v0.12.0`.

The scripts are command-line tools, not an importable Python package: call them as
processes and read their JSON output and the files they write.

## Use from another project

A project can use the Kit in three ways, which combine:

1. **As an agent plugin.** Install it for the project's agents (Codex, Claude Code) as
   in [Install](#install). The agent keeps books wherever the project says (tell it in
   `AGENTS.md`), for example `content/library/<book-id>/`.
2. **As pinned scripts called from code.** A build or import script checks out a
   pinned Kit and runs `audit_project.py` and `build_edition.py --external-assets`,
   then reads `edition.json` (and `edition.<lang>.json` for translations) plus the
   `images/` folder. That JSON is the contract; the project converts it to its own
   format.
3. **Image generation stays on the author's machine.** The Kit uses whatever image
   backend the agent can reach (see [Generate images](plugins/storybook-kit/skills/story-imagegen/SKILL.md)).
   CI and deployed apps only build editions from images already selected.

### ya-place

[ya-place](https://github.com/zifter/ya-place) is a Cloudflare Worker + React PWA.
Its agents are Claude Code (`CLAUDE.md` → `AGENTS.md`) and Codex. Its reader shows
TypeScript editions from `worker/editions/<id>.ts` (`ReaderEdition` in
`shared/book-reader.ts`: ru/en title and credit, chapters, pages with an `id`, ru/en
`text` and `description`) with art in `public/_book-art/<id>/`: `cover.jpg`,
`cover.webp` and `<page-id>.webp`. The Vite build fails without both languages and
every image. These steps are made in ya-place, through its own OpenSpec change:

1. **Plugin for the project's agents, pinned.** From the repository root:

   ```sh
   claude plugin marketplace add zifter/storybook-kit#v0.12.0 --scope project
   claude plugin install storybook-kit@storybook-kit --scope project
   ```

   This writes `.claude/settings.json` (commit it, so every Claude Code session in the
   repository is offered the plugin after the trust prompt):

   ```json
   {
     "extraKnownMarketplaces": {
       "storybook-kit": {
         "source": { "source": "github", "repo": "zifter/storybook-kit", "ref": "v0.12.0" }
       }
     },
     "enabledPlugins": { "storybook-kit@storybook-kit": true }
   }
   ```

   Codex users run once: `codex plugin marketplace add zifter/storybook-kit --ref v0.12.0`
   and `codex plugin add storybook-kit@storybook-kit`.
2. **Where books live.** Working books in `content/library/<book-id>/` (Kit book
   format, committed; images are stored once by content hash). The deployable
   output stays where it is now: `worker/editions/<book-id>.ts` and
   `public/_book-art/<book-id>/`. Add to `AGENTS.md`: "Books are written with the
   Storybook Kit plugin in `content/library/<book-id>/`; primary language `ru` with an
   `en` translation; import with `npm run book:import -- <book-id>`."
3. **Languages.** Create each book with `language: "ru"` and a
   [translation](plugins/storybook-kit/skills/story-workflow/references/project.md#translations)
   `en` (or the other way round). The Kit keeps the same scene IDs in both; the
   reader needs both texts on every page.
4. **Image backend.** From Claude Code: `generate.py --backend codex-cli` (the Codex
   CLI is installed and logged in on the author's Mac); from Codex: its built-in image
   tool. `--backend openai` needs `OPENAI_API_KEY` in the shell, never in `.dev.vars`
   or Worker secrets. No generation runs in CI or in the Worker.
5. **Pinned scripts for the import.** Add `scripts/storybook-kit.lock.json`:

   ```json
   { "repository": "https://github.com/zifter/storybook-kit", "tag": "v0.12.0", "commit": "<commit of v0.12.0>" }
   ```

   and `scripts/import-book.mjs <book-id>` (with `"book:import": "node scripts/import-book.mjs"`
   in `package.json`) that:
   - uses `$STORYBOOK_KIT_DIR` if set, otherwise clones the lock's repository into a
     temporary folder and checks out `commit`;
   - runs `python3 <kit>/plugins/storybook-kit/skills/story-review/scripts/audit_project.py content/library/<id> --quiet`
     and stops on a non-zero exit (Python 3.11+, for example `/opt/homebrew/bin/python3`
     or `uv run --python 3.12 python`);
   - runs `build_edition.py content/library/<id> --external-assets --output <new temp dir>`;
   - reads `edition.json` (ru) and `edition.en.json`, checks that both list the same
     scene IDs, and writes `worker/editions/<id>.ts`: `id`, `title` and `credit` from
     both files, one chapter per run of consecutive scenes with the same `heading`
     (chapter title = heading), one page per scene with `id` = scene ID, `text` =
     `paragraphs` joined by a blank line and `description` = `alt`;
   - converts `images/<SceneID>.*` to `public/_book-art/<id>/<SceneID>.webp`
     (`cwebp -q 82`, from Homebrew `webp`) and the book's cover (`artifacts.cover` in
     `content/library/<id>/project.json`) to `cover.webp` and `cover.jpg`
     (`sips -s format jpeg`);
   - adds the edition to `worker/editions/catalog.ts` if it is new.

   Scene IDs become page IDs, so reader bookmarks survive re-imports and redraws.
6. **Checks.** `npm test` and `npm run build` already validate the imported edition.
   CI does not need the Kit: it builds from the committed `.ts` and images.

## Release (maintainers)

1. In the PR: bump `version` in `plugins/storybook-kit/plugin.json` and
   `plugins/storybook-kit/.claude-plugin/plugin.json`, move the `Unreleased` notes in
   `CHANGELOG.md` under the new version, and run the checks below.
2. After the merge: `git tag -a vX.Y.Z <merge-commit> -m vX.Y.Z && git push origin vX.Y.Z`,
   then `gh release create vX.Y.Z --title vX.Y.Z --notes-file <the changelog entry>`.

## Development

Run local regressions with `python3 -B -m unittest discover -s tests -v` (Python 3.11+),
Studio server tests with
`uv run --no-project --python 3.11 --with-requirements <(uv export --script plugins/storybook-kit/studio/studio.py --no-hashes) --with httpx==0.28.1 python -B -m unittest discover -s tests/studio -v`,
specs with `npx -y @fission-ai/openspec@2.4.0 validate --all --strict`, and manifests
with `claude plugin validate --strict .` and `claude plugin validate --strict plugins/storybook-kit`.
CI runs the same checks, the script entry points on Python 3.9 (each must stop with
the version message) and a gitleaks scan on every pull request.
Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) under `openspec/`.

## License

[MIT](LICENSE) © zifter

