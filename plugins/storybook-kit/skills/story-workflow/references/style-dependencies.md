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
        "image": "illustrations/S13.jpg",
        "attempt": "scenes/S13/attempts/v02/style.json"
      }
    },
    {"id": "main-cast", "kind": "character"}
  ]
}
```

Use a stable asset ID. For generated art-book cards, use the same ID or set
`render_id` to the inventory ID when a card reuses an existing image. A cover crop
or an additional view of an existing asset can share its render ID. Leave
`selected` absent before the first image is selected. Legacy results may have
`style_used` inline in `selected` when their original attempt is unavailable.
Source references and alternative style probes do not follow the current style.

## Reuse image files

Save each generated image once, at its immutable project-relative path.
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
