---
name: story-review
description: Check illustrations against the manuscript, art book, and scene criteria. Use for candidate review, selection, and requested book assembly.
---

# Review illustrations

Open the images and compare their recorded inputs with the current versions in the [project files](../story-workflow/references/project.md). Record whether each required criterion passes, fails, or cannot be checked, with a specific observation. Look at action, subject state and appearance, key objects, composition, and any reserved text area.

For a library book, run [audit_project.py](scripts/audit_project.py) with its
project directory. Check unresolved character and state links, scenes lacking an
interaction pass, and exact image copies before assembly. Review quoted
interaction evidence against the actual action. The script reports working
copies separately from image data embedded in HTML exports.

## Review the sequence

Put the selected frames side by side in reading order, labelled with stable scene IDs. Open the sheet alongside the approved visual references. Compare the same subject across non-adjacent frames, and check neighbouring frames for repeated compositions, changes in costume or setting, visual clues, and reveals. Use full-size images for details hidden in a thumbnail. Record specific frame IDs and observations before selecting frames for assembly.

When comparing candidates, check that they differ in meaningful ways. For a redraw, point to the exact candidate and what must change, then rerun the continuity check on frames that share the corrected prop, character or setting.

For an offline HTML edition with scene-labelled figures, [review_html.py](scripts/review_html.py) checks the expected order, duplicate scene IDs, alt text and image presence and builds an optional contact sheet. Use an order taken from the manuscript anchors or editorial plan. If your export uses other markup, inspect equivalent structure in the renderer. The visual review still requires looking at the images.

Show candidates and the review findings. Update the selected frame when the user accepts it or delegates that choice. Keep the current selection active while replacements are under review. Remove a resolved issue from the open list once the correction is accepted.

To assemble a manuscript with `## S01 | Title | Image description` headings, run
[build_edition.py](scripts/build_edition.py) with the project and a new `--output`
path. It reads the current manuscript and selected scene images from the manifest
and keeps prior exports available. For other manuscript layouts, use the
book's builder and read the same active manuscript pointer. By default, keep the text separately typeset so it can be edited. Open the assembled result and check reading order, legibility, line breaks, margins, and page turns.
