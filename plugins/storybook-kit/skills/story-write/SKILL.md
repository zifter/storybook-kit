---
name: story-write
description: Write an illustrated story manuscript or anchor illustration scenes in an existing text. Use for picture books, personal stories, and chapter illustration plans.
---

# Write the story

Work in the [project format](../story-workflow/references/project.md). Confirm or infer the reader, language, format, and length from the brief.

For a new story, give the protagonist a concrete desire and an obstacle. Make an early attempt change the situation and let the ending follow from a choice or an earlier detail. Read for rhythm and trim narration where an action or an illustration carries the moment.

For a personal memory, find a recognizable detail that affects what happens. Preserve supplied facts in a factual retelling. For a fictional retelling, invent within the freedom the user gave you.

For an existing manuscript, preserve its wording and order of reveals unless adaptation was requested. Cite the author and edition when selecting a source. Ask for an excerpt if the specific edition matters and it is unavailable.

Once the manuscript is ready, build the [character register](../story-workflow/references/characters.md) from the current text. Link character mentions to state cards throughout the working manuscript. Record the visible cast and their states for every scene in the register and scene briefs.

In the same pass, build the [world register](../story-workflow/references/world.md): every place, building, recurring prop and lasting condition whose presence or look changes during the story, with its initial state and the scenes where it changes. Record the time of day of every scene there, including scenes set indoors.

Choose moments where the picture adds something the reader can see. For each scene, record the exact anchor and separate placement, a single visible action, what is already known, and any detail reserved for a later reveal. Check the physical continuity of the action and the page turn. Several scenes can share a paragraph.

Write each `scenes/<S>/spec-vNN.md` with three sections the prompt composer reads: `## Render brief` (the framing and the single visible action, in the generator's language), `## Must show` and `## Must not show` (observable bullets, for example `only the wolf's two yellow eyes are visible in the bushes, not the wolf`). Keep the anchor, placement and reader-language notes above them. Plan the cover as its own scene-like asset with room for the title rather than reusing the first spread. Assign a [stable scene ID](../story-workflow/references/project.md#scene-identity-and-reading-order) once and record order separately from the ID.
