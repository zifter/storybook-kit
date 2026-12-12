# Design

## Context

`read_project` checks only `schema_version`; every script reads `artifacts` and
optionally `scene_order` and ignores other top-level keys, so new optional keys
are backward compatible inside the Kit. The audit is the only place that
validates a manifest, and its exit code is already used as a delivery gate.

## Goals / Non-Goals

**Goals:** machine-checkable formats that a static site can filter and sort on
without normalising; one source of truth for the genre list.

**Non-Goals:** localised genre labels on the site (Libra owns presentation),
multiple genres per book, content ratings or warnings, validating language
tags against the IANA registry.

## Decisions

- **Genre is a single ID from a closed list.** A single primary genre keeps
  catalog shelves unambiguous; a closed list prevents near-duplicates
  (`fairytale`, `fairy-tales`). IDs are lowercase ASCII kebab-case. The list lives
  in `genres.json` (read by the audit) and is explained in `catalog.md`; a test
  keeps both in sync. Alternative considered: free-text tags — rejected, they
  cannot drive navigation. Adding a genre is a non-breaking edit to both files.
- **Age is a string, `"N+"` or `"N-M"`.** Picture books are usually marketed
  with a range (`"3-6"`), longer books with a minimum (`"8+"`); both read
  naturally on a card and parse with one regex. Bounds are integers 0–18 and
  `N < M`; an ASCII hyphen only. A consumer filters "suitable for X" as
  `min <= X` and, for ranges, `X <= max`. Alternatives: an integer minimum
  (loses the upper bound picture books need) or an object `{min, max}` (harder
  to write by hand and to show as-is).
- **Language is a well-formed BCP 47 tag in canonical case.** The audit accepts
  `language[-Script][-REGION][-variant…]` (for example `ru`, `en-GB`,
  `sr-Latn-RS`) and requires the canonical casing so consumers can compare tags
  as strings. Extensions, private use and registry lookups are out of scope.
- **Summary is one plain paragraph of 1–3 sentences, at most 400 characters,**
  written in the book's language. Sentence count is a heuristic: runs of `.`,
  `!`, `?` or `…` followed by whitespace or the end of text. It is good enough to
  catch a pasted synopsis; the limit on length is the hard guard.
- **Audit reports a `catalog` section** with `status` `missing` (no fields),
  `partial`, `checked` or `invalid`, the list of `problems`, and exits non-zero
  when problems exist. `--require-catalog` adds a problem for each missing field
  and for a missing or non-raster `artifacts.cover`.

## Risks / Trade-offs

- [Storybook Studio may reject unknown top-level keys] → unverified; the Kit's
  own scripts ignore them. The PR notes it as an open question for the owner.
- [Closed vocabulary too narrow for some book] → the list includes broad
  buckets (`everyday`, `nonfiction`); extending it is a doc-and-JSON edit.
