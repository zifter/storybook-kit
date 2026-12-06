# Character register

Once the manuscript is ready, create `characters/index.json` and link it from
`project.json` at `artifacts.characters`. Build the register against the current
manuscript, including supplied manuscripts. Keep manuscript wording intact.

Include every distinct character, named or unnamed, including one-scene roles
and animals that act as characters. Record an undifferentiated crowd as one group
in the relevant scene brief. If an individual in that crowd has an identifiable
action or role, give them a character entry.

```json
{
  "schema_version": 1,
  "manuscript": "manuscript/v01.md",
  "characters": [
    {
      "id": "jacques",
      "name": "Жак",
      "description": "Молодой мельник. Короткие каштановые волосы, светлая рубаха.",
      "anchors": [
        {"paragraph": 4, "exact": "Младшего сына звали Жак."}
      ],
      "states": [
        {"id": "default", "description": "Зелёный жилет.", "reference_item": "jacques"},
        {
          "id": "blue-cloak",
          "description": "Голубой дорожный плащ после реки.",
          "reference_item": "jacques-blue-cloak"
        }
      ]
    }
  ]
}
```

- A character ID stays the same across aliases, disguises, transformations,
  visual styles, and revisions. Give states stable IDs scoped to the character.
  The base state uses `default`. Add a state when a change is visible enough to
  need its own guidance. An optional `aliases` array can store names used in the
  text, such as a title or a nickname.
- Anchor each entry to an exact quote in the indicated manuscript. Use a
  one-based paragraph number and enough text to identify the passage. Add
  anchors for passages that establish important visual traits, introduce a
  different name, or mark a state change. Scene briefs record who is visible
  using character ID and state ID, for example `jacques / blue-cloak`.
- Give each character a dedicated reference image and card in the art book.
  Show a readable silhouette and distinctive features on a quiet background.
  Add a separate image for a state that needs different visual guidance, such
  as a change of costume or a transformation. Use scene studies for interaction
  and relative height. Label choices absent from the source as visual proposals
  in the art book.
- `reference_item` points to a `character` card ID on the active
  [art-book board](artbook-board.md). Use the character ID for the base card
  and a distinct stable ID for each additional card. Leave the field absent
  while the image is pending. Record the image and actual style revision in the
  [render inventory](style-dependencies.md).
- Before rendering the series, check that every character has a dedicated
  reference in the chosen style and each visible character state resolves to an
  approved image. Use only visible subjects' references for a scene and record
  their IDs, states and exact image versions with the attempt.
- When the manuscript changes, verify the anchors and scene states before
  carrying them forward. If a reference changes, find attempts that used its
  old version and recheck those scenes. Preserve the character ID.
