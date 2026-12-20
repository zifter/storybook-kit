# Style dependencies

Record the **style actually used**, separate from the current choice. Every style
card in the art-book board has an immutable `revision` (for example
`"id": "gouache", "revision": "v02"`). Reuse that pair when updating unrelated
parts of the board. Give the style a new revision when its visual guidance or
selected study changes. Studio chooses a style card in the current board version.

## Record each render

Before generating a character, illustration, or cover that follows the book's
style, read the current board and its review. Use the actual image of the selected
study for style. Record the precise version and continue recording the images
that were used for appearance, composition, and other roles. Keep those roles
distinct. A reference for a character's appearance can come from an older style.

Save `style.json` with every attempt, alongside the prompt and input snapshot:

```json
{
  "board_version": "v03",
  "style_used": {"id": "gouache", "revision": "v02"}
}
```

Record the pair sent to the generator. A subsequent choice only changes the target
style. When migrating old assets, use a known historical pair or leave it unknown.
Preview style candidates retain their own style ID and revision on the board.

## Keep a render inventory

Link `artbook/render-inventory.json` from `project.json` at
`artifacts.render_inventory`. Include every planned generated visual that should
follow the chosen style, including illustrations omitted from the art-book
preview. The inventory points to the selected result and its attempt.

```json
{
  "schema_version": 1,
  "assets": [
    {
      "id": "s13",
      "kind": "scene",
      "selected": {
        "image": "assets/images/3f9c…e1.jpg",
        "attempt": "renders/s13/attempts/v02.json"
      }
    },
    {"id": "main-cast", "kind": "character"}
  ]
}
```

Use a stable asset ID. For generated art-book cards, use the same ID or set
`render_id` to the inventory ID when a card reuses an existing image. A cover crop
or an additional view of an existing asset can share its render ID. Leave
`selected` absent before the first image is selected. `attempt` names the receipt
that produced the image; the build and `audit_project.py --release` check that the
receipt succeeded and that its result has the image's SHA-256. Legacy results may have
`style_used` inline in `selected`, or an `attempt` pointing at a `style.json`, when
their original receipt is unavailable: the release check lists them as
`legacy_provenance`.
Source references and alternative style probes do not follow the current style.

## Plan and record attempts

Write `renders/plan.json` before calling the generator. Each job names the
exact generator, prompt file, settings used and ordered input files. Use
stable input IDs that identify the state, style or other source and record
each input's role. Use the same asset ID as the render inventory.

```json
{
  "schema_version": 1,
  "jobs": [
    {
      "id": "s07",
      "generator": "host-imagegen",
      "prompt": "scenes/S07/prompt-v02.md",
      "settings": {"format": "jpeg"},
      "inputs": [
        {"role": "character", "id": "jacques/blue-cloak", "path": "artbook/characters/jacques-cloak.jpg"}
      ]
    }
  ]
}
```

[compose_prompt.py](../../story-render/scripts/compose_prompt.py) writes these jobs
from the project files and adds `style_used` and `checks` to each; those fields do not
enter the fingerprint. Run [plan_renders.py](../../story-render/scripts/plan_renders.py) on the book.
It provides a fingerprint built from the provider, settings, prompt bytes,
and each input's role, ID and SHA-256. A moved file with identical bytes can
still match. Use the reported action:

| Status | Action |
| --- | --- |
| `reuse` | Select the recorded result by path. |
| `ready` | Start a new attempt after the budget check. |
| `reconcile` | Check the outstanding provider request before submitting again. |
| `retry_needed` | Inspect the recorded failure or unavailable result and check the remaining budget. |
| `missing_input` | Supply the missing input before rendering. |
| `other_backend` | A matching result was made by another backend or effective settings (only with `--backend`): select it, or rerun it on purpose. |

Write one JSON receipt per attempt under `renders/<asset-id>/attempts/`;
[generate.py and record_attempt.py](../../story-imagegen/SKILL.md) do this for you.
Record `schema_version: 1`, the reported `fingerprint`, the resolved hashed
`inputs`, `prompt_sha256`, `settings`, `generator`, `style_used`, the backend's
`effective` settings, `checks_sha256` and `approved_text_sha256` (the approval in force
at the call). Set
`status` to `planned` before preparing a candidate and `requested` before
sending it. Record the provider request ID when available, and resolve the
same receipt to `succeeded`, `failed` or `unknown`. On success, store the
`result` with its `path` and `sha256`. Point the render inventory's selected
`attempt` to this receipt. Legacy style receipts remain usable for review but
cannot prove that the same inputs were used.

## Reuse image files

Save each new generated image with [store_image.py](../../story-render/scripts/store_image.py)
and use the returned project-relative path and hash. Identical images stored
through this command resolve to the same file.
When a selected candidate, art-book card, cover, or state card uses the same
image, point to that same file. Before saving identical bytes under a new
name, reuse the existing path and record the role or selection separately.
A changed crop, edit, or re-encoding is a separate image with its own inputs.
Standalone HTML exports may embed images so they remain portable. Keep those
export payloads out of the working render inventory.

## Plan regeneration

Run [style_status.py](../../story-render/scripts/style_status.py) with the book
directory. Its JSON reads the active choice from Studio's review (falling back to
the board default) and reports:

| Status | Meaning |
| --- | --- |
| `current` | Selected result used the current style ID and revision |
| `style_changed` | Selected result used a different ID or revision |
| `missing_image` | No selected image is available |
| `unknown_style` | Verify provenance or plan a fresh attempt |
| `awaiting_style` | No chosen style yet |

Review `untracked_board_items` before using the report to plan a batch. It names
character and scene cards whose image does not match an inventory entry. When
the report has a selected style, use `style_changed` and `missing_image` to plan
the affected targets. A report never changes selected images or starts jobs.
Selecting a new attempt changes the inventory pointer and keeps older attempts.
