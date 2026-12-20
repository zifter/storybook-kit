# Story project files

Use these paths relative to the story directory. If an existing project already captures the same relationships, work in its format. When running a single stage, write the requested artifacts and flag any missing inputs.

| Path | Contents |
| --- | --- |
| `story.md` | Goal, reader, language, format, current versions, and open questions. Record the agreed limit if using a paid generator. |
| `brief/v01.md` | The [brief](../../story-brief/references/brief.md): reader, occasion, read-aloud time, genre, plot type, places, people, languages, names, style source; `Status: confirmed` once the owner agreed. |
| `references/setting-v01.md` | [Setting research](../../story-research/SKILL.md) for a real place: terrain, plants, landmarks, light, sources. |
| `plan/concepts-v01.md`, `plan/outline-v01.md` | [Concepts](../../story-plan/SKILL.md) with the owner's choice, and the beat sheet (scene, spread, beat, visible action, word budget). |
| `manuscript/v01.md` | Manuscript snapshot. Preserve supplied wording and record its source in `story.md`. |
| `checks/manuscript-v01.review.json`, `checks/manuscript-v01.{json,md}` | The agent's verdicts on the [story rules](../../story-write/references/story-rules.md) and the scored report; `checks/manuscript-v01.<lang>.{json,md}` for a translation check. |
| `scenes/S01/spec-v01.md` | Stable scene ID, manuscript version, paragraph and exact quote, placement, action, and the `## Render brief`, `## Must show` and `## Must not show` sections read by the prompt composer. |
| `characters/index.json` | [Character register](characters.md) with text anchors, stable IDs, states, and art-book links. |
| `world/index.json` | [World register](world.md): places, props and conditions with states, and the time of day of every scene. |
| `references/index.md` | References and candidates with IDs, source, role, subject or state, file version or stable URL, and current selection. Save usable local references here. |
| `artbook/v01.md` | Visual direction, linked studies and images, subject states, and scene-to-reference mapping. |
| `scenes/S01/attempts/v01/` | Composed `prompt.md`, `checks.json` and `style.json` for one composition. |
| `renders/plan.json`, `renders/<job>/attempts/v01.json` | Render jobs and one receipt per generator call with inputs, status and stored result. |
| `review.md` | Selected frames, candidates awaiting acceptance, open issues, and scenes to recheck. |

## Library discovery

A library contains one folder per book, directly under `library/`. Use a stable lowercase
kebab-case ID for the folder name. The display title can change independently. Create
`project.json` before the first stage so the book is discoverable while it is a draft:

```json
{
  "schema_version": 1,
  "id": "last-ticket",
  "title": "The Last Ticket",
  "artifacts": {
    "manuscript": "manuscript/v01.md"
  }
}
```

Add the optional [catalog fields](catalog.md) `genre`, `age`, `language` and `summary`
at the top level when they are known. They keep `schema_version` 1; books without
them stay valid:

```json
{
  "schema_version": 1,
  "id": "last-ticket",
  "title": "The Last Ticket",
  "genre": "adventure",
  "age": "5-7",
  "language": "en",
  "summary": "A tram conductor loses his last ticket on a rainy night. He follows it across the city before the final stop.",
  "artifacts": {
    "manuscript": "manuscript/v01.md",
    "cover": "illustrations/cover.jpg"
  }
}
```

With only a title, start with an empty `artifacts` object. Add an entry when its file exists.
Paths are relative to the book folder, use forward slashes, and must stay inside it.
Keep the manifest pointed to the current edition of each library artifact. Storybook Studio
recognizes `brief`, `manuscript`, `references`, `artbook`, `cover`, `preview`, and
`contact_sheet`. Preview and contact sheet refer to self-contained HTML. Cover refers to
a raster image (`.jpg`, `.jpeg`, `.png` or `.webp`) that catalogs can show and thumbnail.
Use `edition` for the `edition.json` of the current external-assets edition, a folder
with separate image files built for websites by `build_edition.py --external-assets`. Use
`artbook_board` for the [interactive art book board](artbook-board.md). The manifest indexes
the existing files, including Markdown for working material. Use `characters` for
the machine-readable register consumed by the skills and `world` for the world register.
Use `brief`, `setting`, `concepts`, `outline` and `manuscript_check` for the story
stages' current files; Studio shows `brief` and ignores the others.

## Manuscript approval

The optional top-level `manuscript_approval` records that the owner approved the
current manuscript; a translation entry can hold its own. It keeps `schema_version`
1, and a book without it stays valid. [story-approve](../../story-approve/SKILL.md)
writes it with `approval.py record`:

```json
"manuscript_approval": {
  "manuscript": "manuscript/v02.md",
  "text_sha256": "<SHA-256 of the read-aloud words>",
  "approved_by": "owner",
  "approved_on": "2026-12-20",
  "check": "checks/manuscript-v02.json",
  "check_ok": true,
  "note": "optional"
}
```

| Field | Required | Contents |
| --- | --- | --- |
| `manuscript` | yes | The manuscript the owner read. |
| `text_sha256` | yes | SHA-256 of its read-aloud words (title, scene IDs, headings, image descriptions, paragraphs; links and comments excluded). |
| `approved_on` | yes | `YYYY-MM-DD`. |
| `approved_by` | no | How the owner wants to be named; no contact details. |
| `check`, `check_ok` | no | The self-review report for that file and whether every `must` rule passed. |
| `note` | no | What the owner said. |

The approval is current while the words of the manuscript the manifest points to
(`artifacts.manuscript`, or the translation's `manuscript`) hash to `text_sha256`.
Otherwise it is stale: the words changed after approval, in a new version or by an
edit in Studio. Illustration stages start only with a current approval of the
primary text; `audit_project.py` reports the `approval` section and fails on a
stale or malformed approval, or on a missing one with `--require-approval`.

`approval.py record` also appends every decision to the optional top-level
`approval_history` list, which keeps earlier approvals that the fields above replace:
`{"kind": "manuscript" | "cast", "language", "manuscript", "text_sha256", "board",
"approved_by", "approved_on", "recorded_at"}` (`recorded_at` is the UTC time it was
recorded). Render receipts record `approved_text_sha256`, the approval in force at
the call, so the [retrospective](../../story-retro/SKILL.md) can tell a call made
before the approval from one made after it on the same day. Books without the history
stay valid.

## Translations

One book can be read in several languages. The top-level `title`, `language`,
`summary` and `artifacts` stay the primary language; each other language is an
entry of the optional top-level `translations` list. A book without it is a
single-language book, as before.

```json
{
  "schema_version": 1,
  "id": "last-ticket",
  "title": "The Last Ticket",
  "language": "en",
  "summary": "A tram conductor loses his last ticket on a rainy night.",
  "artifacts": {
    "manuscript": "manuscript/v02.md",
    "characters": "characters/index.json",
    "edition": "editions/v03/edition.json"
  },
  "translations": [
    {
      "language": "ru",
      "title": "Последний билет",
      "summary": "Кондуктор теряет последний билет дождливой ночью.",
      "translator": "Anna Petrova",
      "source": "Translated for this edition",
      "manuscript": "manuscript/v02.ru.md",
      "characters": "characters/index.ru.json",
      "edition": "editions/v03/edition.ru.json"
    }
  ]
}
```

| Field | Required | Contents |
| --- | --- | --- |
| `language` | yes | BCP 47 tag in canonical case, different from the primary `language` and from every other translation. |
| `title` | yes | Title in that language. |
| `summary` | for catalogs | Same format as the top-level [summary](catalog.md), in that language. |
| `manuscript` | yes | The translated manuscript. |
| `translator`, `source` | no | Free text: who translated it and where the text comes from. Other free-form keys such as `author` are kept. |
| `characters`, `world` | no | Registers whose anchors quote this translation's manuscript. |
| `edition` | for websites | `edition.<lang>.json` of the current external-assets edition. |

Scenes and illustrations are shared. A translation manuscript has the same
`## S01 | Heading | Image description` headings with the same scene IDs in the
same order as the primary manuscript; only the heading, the image description
(alt text) and the paragraphs are translated. Keep translation files next to
the primary ones with the language before the extension (`manuscript/v02.ru.md`,
`characters/index.ru.json`, `scenes/S01/spec-v01.ru.md`) so relative character
links in the manuscript keep working. Copy a register for a translation only to
re-anchor it: characters, states and references stay those of the primary
register. When a translation is added or its text changes, build a new
external-assets edition and update every `edition` pointer.

## Review and editing in Storybook Studio

Studio saves book and material comments to `studio/comments.json`. Read it before
revising a project. Each entry has `artifact` (the relative file that was reviewed),
`scene` (a stable scene ID or null), `text`, `id`, and `created_at`. Treat a scene
comment as feedback on that scene even if the user wrote it while viewing an
edition or the contact sheet. Use `artbook/reviews/<version>.json` for selections
and comments on art-book cards. A text comment has an `anchor` with the
one-based paragraph number, the exact quote, its zero-based Unicode code-point
start within the paragraph, and up to 32 characters of prefix and suffix. Use
the exact quote and context to locate the passage in the recorded artifact;
recheck the match before applying feedback to another version.

A comment on a render variant has the receipt (`renders/<job>/attempts/vNN.json`)
as `artifact` and the scene ID as `scene`. When the user selects a variant, Studio
points the scene's render-inventory asset at it, `"selected": {"image": <the receipt's
result path>, "attempt": <the receipt path>}`, creating `artbook/render-inventory.json`
and `artifacts.render_inventory` if the book has none. Only a succeeded receipt whose
stored image matches its `sha256` can be selected; other attempts stay.

Studio saves text edits as new files and updates the artifact pointer in
`project.json`; for a translation it saves `vNN.<lang>.md` and updates that
translation's `manuscript`. Read the current pointer before editing or assembling. If the
current text differs from the version used by a scene, recheck its exact anchor
before rendering. The exported edition stays at the published snapshot until a
new assembly is requested.

Studio reads one edition family: when `artifacts.edition` (an external-assets
`edition.json`) exists, every language reads its HTML from that build, and a separate
`artifacts.preview` is shown only as a *Draft preview*. A book with only `preview`
reads it as before. Studio's thumbnails are previews cached outside the book; Studio
never writes them into a book folder.

## Scene identity and reading order

A scene ID identifies a particular story moment. For a manuscript with scene IDs
in its headings, use that order. For chapter-only layouts with a character
register, set top-level `scene_order` in `project.json` from the editorial scene
plan so the audit can independently check the register's coverage. It does not encode chapter, page number or reading position. Retain the same ID when the scene moves, its anchor changes, or a new candidate is selected. Keep existing IDs in published readers and bookmarks.

For a new scene, pick the next unused ID in the project’s convention (for example `S12`). Inserting it between `S02` and `S03` changes the explicit reading order to `S02 → S12 → S03`. On a split, keep the old ID for the part that retains the original turning point and assign a fresh ID to the other part. Reserve retired IDs so a stale bookmark cannot jump to unrelated content. If no part clearly retains the old moment, retire the ID and allocate new ones.

Keep the current order wherever the project already records placement, such as the scene plan, the manuscript anchors, or the current review table. Use that order for the contact sheet and HTML export. Carry the stable ID into the export where the reader supports it, for example `<figure data-scene="S12">`. An existing reader that already uses a different stable page ID may keep it.

Version an input once a rendering has used it. Record the specific versions used by each attempt, or capture a copy of any input that can change. Update the selection pointer on acceptance.

If the manuscript changes, check the exact quote and its context before moving the anchor. Ask for clarification when the match is ambiguous before rendering that scene again. If a reference changes, find attempts that used the affected version and state. Mark those selections for review with the reason.
