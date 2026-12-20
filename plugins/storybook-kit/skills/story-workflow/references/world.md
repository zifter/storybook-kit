# World register

The [character register](characters.md) tracks who is in a frame. The world
register tracks everything else that changes over the story and that an image
generator would otherwise fill in from habit: places and buildings, recurring
props, season or weather, and the time of day of every scene. Without it a
generator draws the "typical" picture: every house standing, daylight, all props
intact. In a picture book with eight or more scenes, most continuity redraws come
from backgrounds, not from characters.

Create `world/index.json` with the character register and link it from
`project.json` at `artifacts.world`.

```json
{
  "schema_version": 1,
  "source_manuscript": "manuscript/v01.md",
  "subjects": [
    {
      "id": "straw-hut",
      "kind": "place",
      "name": "Соломенный домик",
      "prompt": "a small round hut of golden straw with a conical thatched roof",
      "initial": "absent",
      "anchors": [
        {"paragraph": 4, "start": 38, "exact": "домик был готов", "state": "built"}
      ],
      "states": [
        {"id": "absent", "description": "Ещё не построен.", "exists": false},
        {"id": "built", "description": "Целый домик.", "reference_item": "straw-hut"},
        {
          "id": "ruined",
          "description": "Разметан ветром.",
          "prompt": "only a flat heap of scattered straw where the hut stood"
        }
      ]
    }
  ],
  "scenes": {
    "S01": {"time": "day", "light": "late-summer sun"},
    "S02": {
      "time": "midday",
      "visible": [{"subject": "straw-hut", "state": "built"}],
      "changes": [{"subject": "straw-hut", "from": "absent", "to": "built"}]
    },
    "S05": {
      "time": "evening",
      "visible": [{"subject": "straw-hut", "state": "ruined"}],
      "changes": [{"subject": "straw-hut", "from": "built", "to": "ruined"}]
    }
  }
}
```

## Subjects and states

- `kind` is `place`, `prop` or `condition` (season, weather, a lasting light
  such as a burning lamp). Characters stay in the character register.
- `prompt` describes the subject for the image generator in the generator's
  language. A state `prompt` describes how it looks in that state. `description`
  stays in the reader's language for cards and reviews.
- `initial` is the state before the first scene. A state with `"exists": false`
  means the subject must not appear anywhere in the frame (not built yet,
  carried away, eaten).
- `reference_item` points to an art-book card, as for characters: a `place` card for
  a place, a `prop` card for a prop (a `scene` card also works for a wide view). Key
  places and props that recur in several scenes deserve a reference image; plan it
  with `study_job.py <book> <id> --kind place|prop`. A subject listed in a scene's
  `visible` must exist there: a state with `"exists": false` in `visible` stops the
  prompt composer.
- Anchors work exactly like character anchors: paragraph, code-point offset and
  exact quote in `source_manuscript`, plus the state they establish.

## Scenes

Index every scene ID in reading order.

- `time` is required: `dawn`, `morning`, `day`, `midday`, `evening`, `dusk`,
  `night`, or a short phrase. Keep it consistent with the text, including what a
  window or doorway shows from inside.
- `light` is optional free text for the dominant light (firelight, moonlight).
- `visible` lists subjects deliberately in the frame with their frame state.
- `changes` records transitions in reading order. Its `from` must match the
  state carried over from earlier scenes; the audit reports a mismatch.

A subject's state in a scene is the state carried forward from `initial`
through every earlier change, updated by the scene's own changes. Subjects not
listed in `visible` still have that state: the prompt composer turns it into a
continuity constraint (`no straw hut anywhere`, or `if the straw hut appears in
the background, it is only a flat heap of scattered straw`).
