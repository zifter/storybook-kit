---
name: story-review
description: Check illustrations against the manuscript, art book, and scene criteria. Use for candidate review, selection, and requested book assembly.
---

# Review illustrations

## At a glance

- **Needs:** rendered candidates, the render inventory and an approved text.
- **Stop when:**
  - `audit_project.py --release` reports a problem before a deliverable is built.
  - a criterion cannot be checked from the image.
  - you generated the image yourself: its review is a [fresh-eyes review](#fresh-eyes-review) by another session.
- **Leaves:** a fresh-eyes review record (`vNN.review.json`) per reviewed image, selections in the render inventory and editions built with the [release procedure](../story-workflow/references/release.md).

Scripts are named relative to `<skill-dir>`, the folder that holds this SKILL.md (for example the plugin cache of the host). Run them with that path from the workspace that holds the book, with Python 3.11 or newer: the book path stays relative to your working directory.

Open the images and compare their recorded inputs with the current versions in the [project files](../story-workflow/references/project.md). Record whether each required criterion passes, fails, or cannot be checked, with a specific observation, in the image's review record `renders/<job>/attempts/vNN.review.json` ([format](../story-workflow/references/project.md#review-records)), written by a [fresh-eyes reviewer](#fresh-eyes-review); `review.md` is only a human summary and no script reads it. Look at action, subject state and appearance, faces and hands, key objects, composition, and any reserved text area.

For a library book, run [audit_project.py](scripts/audit_project.py) with its
project directory. Check unresolved character and state links, scenes lacking an
interaction pass, and exact image copies before assembly. Review quoted
interaction evidence against the actual action. The script reports working
copies separately from image data embedded in HTML exports. Its `catalog` section
checks the format of the [catalog fields](../story-workflow/references/catalog.md)
and the cover when they are present; add `--require-catalog` before publishing a
book to a catalog such as Libra to also require all of them. Its `translations`
section checks every language of a translated book: a valid, distinct language
tag, a title, a manuscript with the primary scene IDs in the same order, the
translation's own registers, and with `--require-catalog` its summary.
With `--require-references` it also fails on a manuscript link to a character card
that does not exist, a scene in the register with no visible or mentioned character
and no `reason`, and a book without a world register. `build_edition.py` stops with
the line number on a malformed scene heading, a duplicate or empty scene or a heading
inside a scene, and never copies HTML comments into an edition. In the image review,
check each picture against the brief's Avoid list too.
Its `emotions` section reads the latest spec of every scene with visible characters
in the character register: it warns when a visible character has no
`Emotion: <name> — <emotion>; <body language>` line in Must show or no body language,
when no Must not show bullet names the character together with its default or
turnaround face, and when one expression family fills more than 40% of a
character's scene emotions (half of the book's) across four scenes or more, or four
of a character's scenes in a row. Labels that draw one face count as one family
(puzzled, curious, thinking and wondering are one face;
[expression-families.json](../story-write/references/expression-families.json)).
`--require-emotions` makes these problems; use it before a full series.
These checks read the spec text only. What the images show is checked by the `review`
and `faces` sections: the `review` section reads the review record of every selected
scene image and the `faces` section compares the observed faces across scenes (see
[Fresh-eyes review](#fresh-eyes-review)). Without `--require-review` they warn;
with it, and in `--release`, they fail.
Its `approval` section warns when the approval was given over failed rules or owner
overrides, when render receipts predate the approval, and when the cast approval
(turnaround sheets and line-up) is stale. The audit and the other scripts need
Python 3.11 or newer (`python3 --version`); an older Python stops with a message, not
a traceback.
The full JSON report is the default (`--json`); `--quiet` prints only a summary
line (`audit passed: 0 problems` or `audit failed: N problems`) and one
`<section>: <problem>` line per problem, with the same exit code.
Under `--require-references` the board and the character register must also pass the
shared schema (`board:` and `register:` problems): the same rules Studio and the
prompt composer use. The `compatibility` section warns when the folder name differs
from the project ID or `artifacts.contact_sheet` is not the HTML gallery.
**Before any deliverable, follow the [release procedure](../story-workflow/references/release.md)**:
`audit_project.py --release`, then `build_edition.py --release`.

## Check each batch against its checks

Each composed attempt has a `checks.json` with the scene's must-show items (the `Emotion:` lines among them), a hands check for every character whose hands the spec puts to work, the continuity constraints from the world register and the must-not-show items. After every batch, tile the new candidates with [contact_sheet.py](scripts/contact_sheet.py) `--candidates` and look at the sheet to spot gross defects, then hand each image you would select to a [fresh-eyes reviewer](#fresh-eyes-review): at thumbnail size a face is a few pixels across, so faces and hands are judged on full-size crops. Check in particular:

- the background against the world register: buildings that should not exist yet or any more, a destroyed place drawn intact;
- the time of day, including what windows and doorways show;
- extra or duplicated characters, buildings and props;
- each visible character's costume and state against the reference;
- each face and each visible hand (the checklist below).

A defect shared by several frames points at a missing constraint: fix the world register or the spec and recompose before regenerating.

## Fresh-eyes review

The agent that generated an image never reviews it: it saw the prompt and sees what it
asked for. The review is done by a **different agent or session** (in Claude Code a
subagent, in Orca a dispatched worker, in Codex a new session) that gets only the
image, the spec's Anchor, the `Emotion:` lines, the expression sheet and `checks.json`,
**not** the prompt. The receipt records the generator's session (`generate.py` and
`record_attempt.py` take `--session` or `$STORYBOOK_SESSION`); the audit fails a record
whose reviewer session equals it.

The reviewer writes the record in two passes:

1. **Blind description first**, before reading the planned emotions:
   `review_record.py start <book> <scene> --session <reviewer-session> --agent <name>`
   writes `vNN.review.json` next to the selected image's receipt (`--receipt` for a
   candidate) with one empty `faces` entry per visible character and a `hands` entry
   per character whose hands the spec puts to work, and nothing about the plan. For
   each visible character write `observed`: brows, gaze direction, mouth shape and
   head tilt (a back view: `"face_visible": false` and a note). For each visible hand
   write the finger count, which hand it is (`left_right_clear`), whether palm or back
   fits the action (`palm_side_consistent`), and whether it is a mirrored copy of the
   other hand (`mirrored_copy`).
2. **Then compare with the plan**: `review_record.py compare <book> <scene>` refuses
   while a face or hand is undescribed, then adds each character's planned emotion and
   every line of `checks.json` with an empty verdict. Set `matches_plan` per face, a
   verdict (`pass`, `fail`, `cannot_check`) and an observation per check, and the
   record's `verdict`.

Checklist, for every image:

- Does each face show the spec's emotion at reading size, or the turnaround sheet's
  default face?
- Is this character's face (brows, gaze, mouth, tilt) the same as in another scene?
  Name the scene (`same_as`).
- Hands: five fingers on each visible hand; thumb on the correct side for left or
  right; palm or back consistent with the action (pushing means palms on the surface,
  backs toward the viewer); no two hands drawn as mirrored copies; each hand on the
  correct arm.

`review_record.py check <book>` (and the audit with `--require-review`) fails when a
selected scene image has no record, the record's `image_sha256` is not the selected
image, the reviewer session is the generator session or the generator session is
unknown, a visible character has no `faces` entry, a hands entry shows a defect, a
check has no verdict, or anything is `fail` (or `matches_plan` false, or `same_as`
names a scene) without an owner override (`"overrides": [{"check": "<the check, or
faces:<id>, hands:<id>, verdict>", "by": "owner", "note": "<what the owner said>"}]`).
The `faces` section fails when one character's observed brows, gaze and mouth repeat
in more than three scenes, or in three or more that make up over 30% of the
character's reviewed scenes (an owner override `faces:<id>:repeat` accepts it, for
example a character asleep in several scenes). Fix a failure by recomposing and
regenerating the scene, not by editing the record.

## Review the sequence

Put the selected frames side by side in reading order, labelled with stable scene IDs. Open the sheet alongside the approved visual references. Compare the same subject across non-adjacent frames, each character's face included (the same brows, gaze and mouth in scene after scene is a defect even when each frame matches its label), and check neighbouring frames for repeated compositions, changes in costume or setting, visual clues, and reveals. Use full-size images for details hidden in a thumbnail. Record specific frame IDs and observations before selecting frames for assembly.

When comparing candidates, check that they differ in meaningful ways. For a redraw, point to the exact candidate and what must change, then rerun the continuity check on frames that share the corrected prop, character or setting.

For an offline HTML edition with scene-labelled figures, [review_html.py](scripts/review_html.py) checks the expected order, duplicate scene IDs, alt text and image presence and builds an optional contact sheet. Use an order taken from the manuscript anchors or editorial plan. If your export uses other markup, inspect equivalent structure in the renderer. The visual review still requires looking at the images.

Show candidates and the review findings. Update the selected frame when the user accepts it or delegates that choice. Keep the current selection active while replacements are under review. Remove a resolved issue from the open list once the correction is accepted.

To assemble a manuscript with `## S01 | Title | Image description` headings, run
[build_edition.py](scripts/build_edition.py) with the project and a new `--output`
path. It reads the current manuscript and selected scene images from the manifest
and keeps prior exports available. For a website that loads and resizes images
itself, such as Libra, add `--external-assets` and pass a new directory as
`--output` (for example `editions/v03`). Every build checks each selected image's
bytes (a readable PNG, JPEG or WebP) and, when the inventory names a receipt, that the
image is that receipt's succeeded result; `--preview` leaves such an image out with a
note instead of stopping. It writes `images/<SceneID>.<jpg|png|webp>`,
an `index.html` reader with relative image links, and `edition.json`: `schema_version`,
`id`, `title`, `credit`, `html`, and `scenes` in reading order, each with `id`,
`heading`, `alt`, plain-text `paragraphs`, `image` (relative path or null) and pixel
`width` and `height`, plus `source`: the `manuscript` it was built from and the
`text_sha256` of its words as `approval.py` hashes them, so Studio and the agent can
tell whether the edition still matches the current text. Point `artifacts.edition` at the current `edition.json`; leave
`artifacts.preview` on the self-contained HTML. A book with
[translations](../story-workflow/references/project.md#translations) gets every
language in the same directory: the shared `images/`, `edition.json` and
`index.html` for the primary language (with `language` and a `translations`
list of `{language, edition}`), and `edition.<lang>.json` and `index.<lang>.html`
per translation with the same fields and image paths. Point each translation's
`edition` at its file. The build fails if a translation's scene IDs differ from
the primary ones. For the self-contained HTML of a translation, add
`--language <tag>`; it stops when the translation's scenes differ from the
primary's (a `--preview` may differ). For other manuscript layouts, use the
book's builder and read the same active manuscript pointer. By default, keep the text separately typeset so it can be edited. Open the assembled result and look at it, not only at the build output: take a screenshot or open it in a browser and check reading order, legibility, line breaks, margins, and page turns.

## Contact sheets: batch JPEG and Studio gallery

`contact_sheet.py` writes a JPEG of a batch for you to look at between batches; keep
it out of `project.json`. For Studio, link the HTML gallery from
[review_html.py](scripts/review_html.py) `--contact-sheet` as `artifacts.contact_sheet`
(the audit's `compatibility` section warns about a JPEG there).

## Deliver a finished book in Storybook Studio

When the requested deliverable is a finished book for Studio, follow the
[release procedure](../story-workflow/references/release.md), run
`audit_project.py <book-dir> --require-references`, and check that `project.json`
points to the current `edition` (or `preview`), `artbook_board`, and `characters`
artifacts.

If Studio is available, find the book from its library and open all three sections:

- **Reading** opens the current edition with the complete text, working contents links when present, and the selected images in reading order.
- **Art book** opens the visual board with the selected style, individual character studies, and representative scenes.
- **Characters** opens the named register with individual cards. Open a character card and check that its reference image loads.

Report any unfinished artifact or Studio check you could not perform. For illustration-only work, verify the gallery, selected images, and their project links within the requested scope.
