# Design

## Context

A book folder has one manuscript pointer (`artifacts.manuscript`), optional
character and world registers whose anchors quote that manuscript by paragraph
and offset, a render inventory that selects one image per scene ID, and catalog
fields (`language`, `summary`) at the top level. `build_edition.py` parses
`## S01 | Heading | Alt` sections and pairs them with the selected images.
Libra reads `artifacts.edition` and the catalog fields.

## Goals / Non-Goals

**Goals:** several languages in one book folder with one set of scenes and
images; every existing single-language book and consumer keeps working;
editions a website can serve per language without copying images.

**Non-Goals:** machine translation, per-language illustrations (text in
images), per-language covers, translating character or world registers
themselves (only their anchors are per language), Studio UI for switching
languages.

## Decisions

- **Primary language stays at the top level.** `title`, `language`, `summary`,
  `artifacts.manuscript`, `artifacts.characters`, `artifacts.world` and
  `artifacts.edition` describe the primary language exactly as today. Old
  readers of the manifest see a complete single-language book.
- **`translations` is a list of objects**, not a map, so order is explicit and
  each entry is self-describing:
  `{language, title, summary, manuscript, translator?, source?, characters?,
  world?, edition?}`. Other keys (for example `author`, `translation_year`)
  are kept as free-form metadata like at the top level. `language` is a
  canonical BCP 47 tag, unique across the book and different from the primary.
- **Scenes are shared by ID.** A translation manuscript must have the same
  scene IDs in the same order as the primary manuscript (or `scene_order`).
  Images come from the one render inventory by scene ID, so a scene shows the
  same illustration in every language. Heading and alt text are translated in
  the scene heading line.
- **Anchoring per language.** Registers quote paragraphs of one manuscript, so
  a translation may point at its own `characters` / `world` register whose
  `source_manuscript` is a translation manuscript; the audit runs the same
  graph and world checks on it. Without them only scene alignment is checked.
  Keeping translation files next to the primary ones with a language suffix
  (`manuscript/v02.ru.md`, `characters/index.ru.json`) keeps relative character
  links in the manuscript working without rewriting the text.
- **One edition directory, one manifest per language.** `--external-assets`
  writes `images/` once, `edition.json` + `index.html` for the primary
  language and `edition.<lang>.json` + `index.<lang>.html` per translation.
  Each manifest is a complete schema-version-1 edition (same fields as today
  plus `language`), so a reader needs no merging logic and old readers of
  `edition.json` are unaffected. The primary manifest adds
  `translations: [{language, edition}]` so a site can find the others from one
  file; `project.json` translations point at their file with `edition`.
  `language` and `translations` are only written when the project has a
  `language` / translations, so a legacy build is byte-for-byte unchanged.
- **Failing early.** The build fails (and writes nothing) when a translation's
  scene IDs differ from the primary's, when two translations share a language,
  or when a manuscript is missing.

## Risks / Trade-offs

- [Registers are duplicated per language] → only anchors differ; the audit
  catches stale anchors in each.
- [A translation added after an edition was built has no edition file yet] →
  the audit reports a translation `edition` that does not exist; Libra requires
  an edition for every translation before publishing.
