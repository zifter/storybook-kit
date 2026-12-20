---
name: story-artbook
description: Build an art book with visual studies, character turnaround sheets and a height line-up approved by the owner, and observable scene criteria for consistent illustrations across a story.
---

# Build an art book

## At a glance

- **Needs:** an approved manuscript, the brief's Style reference, Cast and Likeness.
- **Stop when:**
  - the owner has not chosen a style (unless they left it to you).
  - the cast approval (`approval.py check --cast`) is not `approved` before the first scene.
- **Leaves:** a versioned board with style, character, line-up, place and prop cards, and the cast approval.

Start only after the [manuscript approval gate](../story-approve/SKILL.md#3-the-gate) passes. The style comes from the owner: use the brief's Style reference. If it is open or says "propose options", show two or three treatments on the board and wait for the owner's choice; never pick a style alone unless the owner explicitly left it to you (a real lesson: a style chosen without asking was replaced by the owner's reference image, and every render in it was redone).

Use the current manuscript, scenes, and [reference register](../story-workflow/references/project.md). If the visual direction is open, compare two or three treatments of the same scene with its action, character, and viewpoint held constant. If the style is specified, start with the needed studies. Use an available image tool to create the requested samples or flag which images still need rendering.

## Make the direction visible

Put the actual images in a board or art-book view with short captions. Use linked external references when they can be opened and credited. Explain what to take from each one, such as large background shapes or one sharp accent around the story prop.

Show at least one representative scene study before a full series. If the story mixes substantially different lighting or settings, add a second study that tests that difference. For style options on the same scene, hold the characters, story action and framing constant so the viewer can compare the medium and visual treatment. Show the options together at the same scale.

## Cast turnarounds and line-up

The cast is fixed and approved **before any scene is rendered** (a real lesson: the
owner asked for the family's likeness after every scene was drawn, the text gained a
person, and the family references were redone three times for height). Take the cast
and the likeness from the confirmed brief (Cast, Likeness); if either is open, go
back to the [brief](../story-brief/SKILL.md).

1. **Turnaround sheet per character**, in the chosen style, on a plain background:
   front, three-quarter left, three-quarter right, profile, back, and a face
   close-up, all on one sheet at the same scale. It is the character's `character`
   card on the [board](../story-workflow/references/artbook-board.md) and its
   dedicated reference. Draw the turnaround sheet, its face close-up included, with a
   **neutral, relaxed face**: level brows, eyes forward, mouth closed and relaxed,
   head straight. No smile, smirk, raised brow or pout: the sheet is identity, not
   mood (a real lesson: a sheet with a raised brow and pursed lips became the face of
   four scenes in a row). `study_job.py --kind character` adds this rule to the
   sheet's prompt.
2. **Likeness from photos.** When the brief's Likeness says a person is drawn from
   photos, use the owner's photos as the generator's input from where the owner
   keeps them. Never copy them into the book folder, a reference register, a render
   receipt's inputs or any repository, and never describe private details. The
   approved turnaround sheet carries the likeness from then on: every later render
   uses the sheet, not the photos.
3. **Expression sheet per main character** (every character visible in two scenes
   or more), on-model with the turnaround sheet: eight to ten clearly different
   emotions the story needs (for example happy, curious, proud, surprised, worried,
   tired, sad, scared, determined, sleepy), each labelled, same face, hair and
   clothes. It is a `character` card with the id `<character>-expressions`. The
   prompt composer attaches it to every scene with the character, naming the row of
   the spec's emotion, and tells the generator not to copy the expression or head
   tilt of the turnaround sheet; a scene still inherits whatever face the turnaround
   sheet shows, so keep that one neutral (a real lesson: every character smiled the
   same smile in every scene).
4. **Height line-up** made from the approved sheets: all main characters side by
   side, front view, on one ground line with faint height marks, in the brief's
   relative heights (or the owner's answer). It is a `scene` card with the id
   `lineup` on the board. Crop nothing from it; the sheets stay the references.
5. **Owner approval.** Show the sheets, the expression sheets and the line-up together
   and ask for changes (face, hair, beard or moustache, clothes, height, an emotion
   that reads wrong). Ask explicitly whether **the turnaround faces are neutral**
   (level brows, eyes forward, mouth closed, head straight, in every view and the
   close-up); redraw any sheet that is not. Redo only what the owner names.
   When the owner approves, record it:

   ```sh
   python3 <skill-dir>/../story-approve/scripts/approval.py record library/<book-id> --cast --neutral-confirmed --by owner --note "<what the owner said>"
   ```

   `--neutral-confirmed` is required: it records that the owner confirmed the neutral
   faces (`neutral_faces_confirmed`); an approval without it is `unconfirmed` and does
   not pass the check. It stores the SHA-256 of every character card's image
   (turnaround and expression sheets) and the line-up in `cast_approval` in
   `project.json`, and warns about a main character without an expression sheet. `approval.py check library/<book-id> --cast`
   exits 0 only while the cards are unchanged; [render](../story-render/SKILL.md) and
   [image generation](../story-imagegen/SKILL.md) check it before the first scene.
   A new, changed or removed card makes it stale: show the change and record again.

`<skill-dir>` is the folder that holds this SKILL.md; the scripts need Python 3.11 or
newer. Generate a separate card only for a state the sheet does not show (a
costume change), using the sheet as its reference.

## The rest of the board

Give every character in the [register](../story-workflow/references/characters.md) a dedicated reference and link its states to the relevant board cards. Give recurring places and props from the [world register](../story-workflow/references/world.md) a reference card when several scenes show them. Review that coverage before handing the board off for the full illustration series.

Judge the study at reading size and thumbnail size. Record the medium, palette, proportions, lighting, and room for variation. Specify where detail belongs, which areas stay quiet, and which recurring props or silhouettes must stay recognizable. Point to a specific approved image and version when handing off. Present the board for approval unless the owner explicitly left the choice to you. If visuals are unavailable, label it a text-only draft.

For each scene, identify the visible subjects and their states, the exact reference versions, the action and details a reader must see, any reveal to hold back, the format, and any area needed for text. Express requirements as observable criteria. For example, a scene viewed in profile can require a brass-buttoned cap and a rust-red scarf.

Store the style's exact generator text in a file and point the style card's `prompt` field at it; the prompt composer uses that text and the card's study image for every render. Plan the art book's own images (style options, turnaround and expression sheets, the line-up, place and prop cards, the cover) with [study_job.py](../story-render/scripts/study_job.py): style options need no chosen style, and `study_job.py <book> --next` lists the first missing study and what it needs, which is where a text-only run stops. Write characters' and world subjects' `prompt` fields in the generator's language next to their reader-language descriptions.

Save the current art book, its selected studies, and the [interactive board manifest](../story-workflow/references/artbook-board.md) with actual style options, character studies, and representative scenes. On revision, read the review for the current board version and use its comments and selected style. Give each style treatment a [stable ID and immutable revision](../story-workflow/references/style-dependencies.md). Maintain the inventory pointers for generated visual studies that follow the selected style. Flag scenes that depend on a missing or unresolved visual reference.
