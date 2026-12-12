# Design

## Context

`build()` parses `## S01 | Heading | Alt` sections from the active manuscript,
strips character links, resolves selected images from the render inventory (or
`scenes/<ID>.jpg`), and formats either the book's `reader.html` template or a
built-in page. The output file is opened with mode `x`.

## Goals / Non-Goals

**Goals:** one parse of the manuscript feeding both forms; a manifest that a
static site can render without parsing HTML; no new dependencies.

**Non-Goals:** thumbnails or resized variants (Libra makes them), uploading,
updating `project.json` automatically, Markdown-to-HTML formatting beyond what
the current reader does.

## Decisions

- **Flag, not a separate script.** `--external-assets` reuses the same parsing,
  validation and template code, so both forms always contain the same text and
  images. The default stays self-contained.
- **Output is a new directory, published atomically.** The build writes into a
  temporary sibling directory and renames it to `--output` only after every file
  is written; if `--output` exists the build fails before writing. A failed
  build leaves nothing behind, and earlier editions are never touched.
- **Image files are named by scene ID**, `images/S01.jpg`. Scene IDs are stable
  and unique, so names never collide; editions are versioned by directory, so
  content hashes in file names are unnecessary. `.jpeg` is normalised to `.jpg`.
  Files are copied, not hard-linked, so a published edition cannot change if a
  working file is edited in place.
- **Sizes from headers.** Width and height are read from PNG `IHDR`, JPEG
  `SOFn` and WebP `VP8 `/`VP8L`/`VP8X` chunks using the standard library. A file
  whose size cannot be read fails the build, the same way an unsupported format
  does today.
- **Manifest fields follow the contract agreed with Libra:** `schema_version`,
  `id`, `title`, `credit`, `html`, `scenes[{id, heading, alt, paragraphs, image,
  width, height}]`. Paragraphs are the plain text the reader shows (character
  links removed). `image`, `width`, `height` are `null` for a scene without an
  illustration in `--preview` builds. Paths are relative to the edition
  directory and use forward slashes.
- **`index.html` uses `width`, `height`, `loading="lazy"`** on each image so the
  page does not shift while images load.

## Risks / Trade-offs

- [Images are duplicated inside the book when the edition is built there, and
  the audit reports the copies as duplicate files] → acceptable and visible;
  editions can also be built outside the book folder.
- [A `reader.html` template that assumes embedded images] → the template only
  receives the `{reading}` markup; relative `src` works for any template.
