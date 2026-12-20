# Art book board and review

The art book skill writes a versioned board in `artbook/board-<version>.json` and sets
`project.json` → `artifacts.artbook_board` to that relative path. Keep the written
art direction and guidelines linked as `artifacts.artbook`. Storybook Studio displays
the board using the actual project images.

```json
{
  "schema_version": 1,
  "version": "v01",
  "selected_style": "paper",
  "items": [
    {
      "id": "paper",
      "kind": "style",
      "revision": "v01",
      "title": "Cut paper",
      "image": "artbook/studies/paper.jpg",
      "caption": "Broad matte shapes and restrained edge shadows."
    },
    {
      "id": "conductor",
      "kind": "character",
      "title": "The conductor",
      "image": "artbook/characters/conductor/v01/reference.jpg",
      "style": "paper"
    },
    {
      "id": "s01",
      "kind": "scene",
      "title": "S01 · The last ticket",
      "image": "artbook/studies/s01.jpg",
      "style": "paper"
    }
  ]
}
```

- A style card can carry `prompt`: the project-relative path of a text file with the
  style description sent to the generator. The prompt composer requires it for the
  selected style, together with the card's study `image`.
- IDs and versions use lowercase letters, digits and hyphens (at most 80 characters).
  The ID is unique within the board. Preserve it across revisions for the same subject
  or option.
- `kind` is `style`, `character`, `scene`, `place` or `prop`. `place` and `prop` cards
  are the references of recurring places and props in the
  [world register](world.md): a subject state's `reference_item` names the card.
- Every card has a `title` and an `image`. The audit (under `--require-references`),
  the prompt composer, the study planner and Studio validate the board with one shared
  schema (`story-render/scripts/board_schema.py`), so a board one of them accepts is
  accepted by all of them.
- Image paths are relative to the project folder. Use JPEG, PNG or WebP. Caption and
  style are optional. A style link refers to a style card in the same board. In a
  scene card, include the manuscript scene ID in the title. For generated cards,
  track the actual style revision in the [render inventory](style-dependencies.md).
- A `character` card shows one named character with a dedicated image and stable ID:
  its turnaround sheet (front, three-quarter left and right, profile, back and a face
  close-up), drawn with a neutral face: the sheet fixes identity, not mood. Link character cards from the [character register](characters.md). Put
  group compositions and relative scale in a separate `scene` card; the height
  line-up of the cast is the `scene` card with the id `lineup`. A main character's
  expression sheet (eight to ten labelled emotions, on-model) is a `character` card
  with the id `<character>-expressions`; the prompt composer attaches it to every scene
  with that character.
- `approval.py record --cast --neutral-confirmed` hashes the images of every `character` card and the
  `lineup` card of the active board into `cast_approval` in `project.json`;
  `approval.py check --cast` reports `approved`, `missing`, `stale`, `invalid` or
  `unconfirmed` (recorded without the owner's confirmation that the turnaround faces
  are neutral).
- Add a new board version when replacing a reviewed image or revising its visual
  direction. Preserve the prior board and recorded inputs. A draft can have no cards.
- Omit `selected_style` while the choice is open. Write it only when the direction was
  already selected outside Studio.

Studio writes the current choice and item comments to
`artbook/reviews/<version>.json`, with `board_version`, `selected_style`, and
`comments` (each with `id`, `item_id`, `text`, and `created_at`). Read that version’s
review before revising the board or rendering. When present, its selection takes
precedence over the board default. A comment describes the version it was made on.
When making a new attempt, use relevant comments on the specific version as revision
input and keep the previous image available. A style change does not trigger a render.
