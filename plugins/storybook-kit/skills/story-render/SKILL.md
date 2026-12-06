---
name: story-render
description: Render story illustrations from scene specs and an art book. Use for candidate compositions or a targeted redraw.
---

# Render illustrations

Check that the scene's quote matches the manuscript version, necessary references are readable and identified by version, and the image tool supports the required format and inputs. Check the agreed limit before spending on paid generation. For a full series, use the visual board and representative study selected at the art-book stage. Read any [Studio comments on the scene](../story-workflow/references/project.md#review-and-editing-in-storybook-studio). Read the [current board review](../story-workflow/references/artbook-board.md) for the user’s selected style and any relevant scene comments. Record the board version, the actual style ID and revision, and the specific approved inputs using the [style dependency contract](../story-workflow/references/style-dependencies.md). When a style changes, run the dependency check and use its affected targets to plan the requested regeneration. A readiness request ends with the findings and any missing inputs.

Before a new full series, use the [project audit](../story-review/scripts/audit_project.py)
with `--require-references` to check scene coverage and visible-state references.
For repeatable runs, write a [render plan and local attempt records](../story-workflow/references/style-dependencies.md#plan-and-record-attempts).
Use the planner before calling the generator. Resolve an unknown submission
through its existing request before retrying.

For each candidate, record the framing, exact prompt, available model settings, and specific input versions in the [attempt directory](../story-workflow/references/project.md). Resolve the visible characters and their states through the [character register](../story-workflow/references/characters.md). Send the corresponding images as references and record the versions actually used. For multiple requested candidates, use distinct compositions with separate prompts and calls. Reserve space for separately typeset text when specified.

If the tool cannot accept a key reference, flag the limitation before treating the result as ready. If generation is unavailable, leave the prompts and mark the scenes awaiting render. Use an existing result for identical inputs unless a new candidate was requested. If a call's outcome is unknown, check for a result before retrying. Link a redraw to the issue it addresses and keep candidates available for comparison.
