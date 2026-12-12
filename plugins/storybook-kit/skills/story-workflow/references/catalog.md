# Catalog metadata

Optional top-level fields in `project.json` that let a library or website such as
Libra list a book by genre, reader age and language. They do not change
`schema_version`; a book without them stays valid. Write them when you create the
book and keep them current. Run `audit_project.py --require-catalog` before
publishing to check that all of them and a cover are present.

| Field | Format | Example |
| --- | --- | --- |
| `genre` | One ID from the vocabulary below. | `"fairy-tale"` |
| `age` | `"N+"` (minimum reading age) or `"N-M"` (recommended range). Integers 0–18 without leading zeros, `N < M`, ASCII hyphen. | `"3+"`, `"6-9"` |
| `language` | BCP 47 tag `language[-Script][-REGION][-variant]` in canonical case. | `"ru"`, `"en-GB"`, `"sr-Latn-RS"` |
| `summary` | One plain-text paragraph of 1–3 sentences, at most 400 characters, in the book's language. No line breaks or Markdown. | `"Кондуктор теряет последний билет..."` |

A book with [translations](project.md#translations) keeps the primary
language's `language` and `summary` at the top level and gives every
translation its own `language`, `title` and `summary`; `genre`, `age` and the
cover are shared. `--require-catalog` checks the translations too.

Catalogs also show `artifacts.cover`: a raster image inside the book folder with a
`.jpg`, `.jpeg`, `.png` or `.webp` extension.

## Choosing values

- **Genre.** Pick the single genre a reader would browse for first. A tale with
  talking animals told as a traditional tale is `fairy-tale`; a realistic story
  about a pet is `animals`. Use `everyday` for realistic stories about home,
  school and family, and `memoir` for personal or family memories.
- **Age.** Use a range for picture books, where both too young and too old
  matter (`"3-6"`), and a minimum for longer texts (`"9+"`). Take it from the
  reader named in the brief: "for a six-year-old" becomes `"5-7"` or `"6+"`.
- **Language.** The language of the manuscript text, not of the conversation.
  Add a region or script only when it matters for the text (`"pt-BR"`,
  `"sr-Latn"`).
- **Summary.** What the story is about and what is at stake, without the ending.
  Write it once the manuscript exists and revise it when the story changes.

## Genre vocabulary

The list is closed: use only these IDs. The machine-readable copy is
[genres.json](genres.json); keep both in sync when adding a genre.

| ID | Use for |
| --- | --- |
| `fairy-tale` | Folk and fairy tales, retellings, fables. |
| `fantasy` | Invented worlds and magic outside a traditional tale. |
| `adventure` | Journeys, quests, rescues. |
| `animals` | Stories centred on animals, realistic or anthropomorphic. |
| `everyday` | Realistic home, school, family and friendship stories. |
| `bedtime` | Quiet stories meant for reading before sleep. |
| `humor` | Stories whose main purpose is to be funny. |
| `mystery` | Puzzles, secrets, detective stories. |
| `science-fiction` | Space, robots, future technology. |
| `holiday` | Stories tied to a holiday or season. |
| `poetry` | Verse and rhymed stories. |
| `nonfiction` | Explanatory books about real things. |
| `memoir` | Personal and family memories. |
