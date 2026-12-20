---
name: story-approve
description: The manuscript approval gate. Show the owner the full story text with its self-review score, record their approval in project.json, and block every illustration stage until the current manuscript is approved. Use after a draft passes its self-review, after any text change, and before references, art book, rendering or image generation.
---

# Manuscript approval gate

## At a glance

- **Needs:** the current manuscript and its passing self-check.
- **Stop when:**
  - the owner has not seen the full current text.
  - the words changed since they were shown (`--expect` refuses).
- **Leaves:** `manuscript_approval` (and `approval_history`) in `project.json`.

The owner approves the words before anyone spends time or money on pictures. Images
made before the text was approved are redone when the text changes (a real lesson:
the text was not shown before the images were made). The approval is recorded in
`project.json` as `manuscript_approval` with the manuscript path and the SHA-256 of
its read-aloud words, so any later change to the words, by an agent or in Studio,
makes it stale.

`<skill-dir>` is the folder that holds this SKILL.md. Its scripts need Python 3.11 or
newer (`python3 --version`); on an older one they stop with a message naming a newer
interpreter to use.

## 1. Show the full text

Show the owner, in the chat:

- the **full manuscript text**, every scene with its heading, not a summary;
- the self-review line from `checks/manuscript-vNN.md`: rules passed, word count,
  estimated read-aloud minutes, any `should` rule left failing and why;
- what is decided later: the illustration style comes from the brief's Style
  reference and is asked at the art-book stage, not chosen now.

Then ask a direct question: approve as is, or what to change. Silence, a thumbs-up
on a summary or approval of an outline is not approval of the text.

## 2. Record or revise

If the owner asks for changes, revise in [story-write](../story-write/SKILL.md) as a
new version, run the self-review again and show the full text again.

When the owner approves, record it for the current manuscript:

```sh
python3 <skill-dir>/scripts/approval.py record library/<book-id> --by owner --expect <text_sha256> --note "<what the owner said>"
```

`--expect` is the `text_sha256` of the report you showed (`checks/manuscript-vNN.json`):
the record refuses when the words changed since, for example after an edit in
Studio, so the owner never approves words they did not see. `--by` defaults to
`owner`; `--date` must be a real calendar date.

`--by` is how the owner wants to be named (`owner` by default; no contact details).
It writes:

```json
"manuscript_approval": {
  "manuscript": "manuscript/v02.md",
  "text_sha256": "…",
  "approved_by": "owner",
  "approved_on": "2026-12-20",
  "check": "checks/manuscript-v02.json",
  "check_ok": true,
  "note": "approved, keep the refrain"
}
```

For a translation, add `--language <tag>`: the approval goes into that entry of
`translations`. The script warns when there is no check report for the text or the
report has failed rules, or when the report is stale because the brief, outline,
setting, concepts or review changed after it (it then links no report). The owner's
approval still counts for the owner's decision, but **publication needs a current
passing check**: `audit_project.py --require-approval` fails for an approved text
whose check report is missing, failed or stale, unless the brief says
`Text: supplied`. A translation's approval also records the primary's words
(`source_text_sha256`); when the primary's words change, the translation's approval
becomes stale until it is compared and approved again. When the
owner keeps a result the rules fail (a text a little longer than the read-aloud
time), record an [owner override](../story-write/references/story-rules.md#owner-overrides)
in the review file and rerun the report first: the approval then lists the
overridden rules in `overrides`.

## 3. The gate

Before [finding references](../story-references/SKILL.md), [building the art
book](../story-artbook/SKILL.md), [rendering](../story-render/SKILL.md) or
[generating images](../story-imagegen/SKILL.md), run:

```sh
python3 <skill-dir>/scripts/approval.py check library/<book-id>
```

It exits 0 only when every text is approved and unchanged since, including every
translation language the confirmed brief asks for: a requested language with no
translation is `missing`. A language the owner deferred is listed in the brief's
`Deferred languages` and is skipped. On any other status (`missing`, `stale`,
`invalid`), stop and come back here. `--primary` checks only the primary text (for a
study while translation is still under way); `--language` names the languages to
check, and a named language without a text is `missing`; `--quiet` prints one line
per text.

The project audit reports the same: its `approval` section is `approved`,
`partial`, `missing`, `stale` or `invalid`; a stale or malformed approval fails the
audit, a missing one warns when render receipts already exist, and
`audit_project.py --require-approval` fails on any text that is not approved. Run it
with `--require-approval` before publishing. For a book with translations,
`--require-approval` fails until every translation is approved in
[story-translate](../story-translate/SKILL.md): at this stage that is expected. The
audit also warns when the approval was given over failed rules or owner overrides,
and when render receipts predate it.

The art book has a second gate for the cast: the owner approves the turnaround
sheets (with neutral faces) and the height line-up with
`approval.py record --cast --neutral-confirmed` and every scene
render checks `approval.py check --cast` (see
[story-artbook](../story-artbook/SKILL.md#cast-turnarounds-and-line-up)).

`text_sha256` covers the title, the scene IDs, headings and image descriptions and
the paragraphs as read aloud. Character links, HTML comments and line wrapping do
not change it, so a new manuscript version that only adds links stays approved.

## After approval

Any change to the read-aloud words makes the approval stale: show the owner the
changed scenes (or the full text if they want it) and record the approval again.
Translations are approved separately, after the
[translation check](../story-translate/SKILL.md).
