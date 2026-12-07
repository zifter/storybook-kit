# Character register

Once the manuscript is ready, create `characters/index.json` and link it from
`project.json` at `artifacts.characters`. Build the register against the current
manuscript, including supplied manuscripts. Keep its wording and preserve the
source version. Save a new Markdown revision with the links and point
`artifacts.manuscript` to it. In the register, record `manuscript` as the linked
revision and `source_manuscript` as the source for exact anchors.

Include every distinct character, named or unnamed, including one-scene roles
and animals that act as characters. Record an undifferentiated crowd as one group
in the relevant scene brief. If an individual in that crowd has an identifiable
action or role, give them a character entry.

```json
{
  "schema_version": 1,
  "manuscript": "manuscript/v02.md",
  "source_manuscript": "manuscript/v01.md",
  "characters": [
    {
      "id": "jacques",
      "name": "Жак",
      "description": "Молодой мельник. Короткие каштановые волосы, светлая рубаха.",
      "anchors": [
        {"paragraph": 4, "start": 20, "exact": "Жак", "state": "default"}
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
  ],
  "scenes": {
    "S01": {"visible": [{"character": "jacques", "state": "default"}]},
    "S07": {
      "visible": [{"character": "jacques", "state": "blue-cloak"}],
      "changes": [{"character": "jacques", "from": "default", "to": "blue-cloak"}]
    }
  }
}
```

## Link manuscript, cards, and scenes

- Create one Markdown card per state at `characters/<character-id>/<state-id>.md`.
  Include the character name, state, distinguishing traits, and linked reference
  image when available. Create the card even when its image is pending.
- Link every explicit, unambiguous character reference in manuscript prose and
  dialogue, including aliases, roles, and transformations. Preserve the exact
  display words and inflection. For example, from `manuscript/v02.md`, write
  `[маркиза де Карабаса](../characters/jacques/blue-cloak.md)` after the cloak is
  put on. Include pronouns when they establish or distinguish a state and their
  referent is clear. Use the actual state at the point described, including
  flashbacks and changes within one scene. Keep dialogue speakers and invisible
  characters in the text links even when omitted from a particular illustration.
- Index every stable scene ID in `scenes`. In `visible`, list the ID and state of
  each character in the frame. Use a separate optional `mentioned` list for
  off-frame participants or characters referred to in that scene. Keep both
  states when a scene spans a change. Record transitions in order under
  `changes` using character ID, previous state and next state, and use the exact
  frame state in the illustration brief. Copy the visible IDs and states into
  standalone briefs when writing them.
- Audit after linking: each local link resolves to a state card, stripping the
  added links recovers the source wording, and every scene entry resolves to the
  declared character and state. Review the manuscript scene by scene to catch
  unnamed roles, inflections, aliases and changes the link audit cannot infer.
  Keep editorial links in the working manuscript. Use clean prose in the reader
  edition unless the user asks for an interactive cast there.

## Record interactions as scene edges

Use `visible` and `mentioned` for participation. For each scene, add
`interactions` with the directed actions between distinct characters supported
by the text. An empty array records that the scene was reviewed and has no
such actions. Each edge has `from` and `to` objects with `character` and `state`
IDs, a short action ID in `kind` (for example `helps`), and `evidence` with
`paragraph`, `start`, and `exact` in the source manuscript. Choose the states
at the action, which can differ from the selected illustration frame. Use
reading order for repeated actions in the same scene. A graph may derive
co-presence from participation independently.

Character traits and state descriptions are authored in the register. An
optional `prompt` on a character or a state holds the same traits in the image
generator's language; the prompt composer prefers it over `description`. Derive
the Markdown cards and display captions from those fields. Preserve exact
descriptions in immutable render inputs when needed to reproduce an older
attempt.

## Identity and visual references

- A character ID stays the same across aliases, disguises, transformations,
  visual styles, and revisions. Give states stable IDs scoped to the character.
  The base state uses `default`. Add a state when a change is visible enough to
  need its own guidance. An optional `aliases` array can store names used in the
  text, such as a title or a nickname.
- Anchor each entry to an exact quote in `source_manuscript`. Use a
  one-based prose paragraph number, zero-based Unicode code-point offset within
  it, exact quote, and state ID. Count prose paragraphs in reading order and
  skip headings. Record the links as anchors in the register. Add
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
