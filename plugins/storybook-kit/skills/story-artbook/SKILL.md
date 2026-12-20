---
name: story-artbook
description: Build an art book with visual studies and observable scene criteria for consistent illustrations across a story.
---

# Build an art book

Start only after the [manuscript approval gate](../story-approve/SKILL.md#3-the-gate) passes. The style comes from the owner: use the brief's Style reference. If it is open or says "propose options", show two or three treatments on the board and wait for the owner's choice; never pick a style alone unless the owner explicitly left it to you (a real lesson: a style chosen without asking was replaced by the owner's reference image, and every render in it was redone).

Use the current manuscript, scenes, and [reference register](../story-workflow/references/project.md). If the visual direction is open, compare two or three treatments of the same scene with its action, character, and viewpoint held constant. If the style is specified, start with the needed studies. Use an available image tool to create the requested samples or flag which images still need rendering.

## Make the direction visible

Put the actual images in a board or art-book view with short captions. Use linked external references when they can be opened and credited. Explain what to take from each one, such as large background shapes or one sharp accent around the story prop.

Show at least one representative scene study before a full series. If the story mixes substantially different lighting or settings, add a second study that tests that difference. For style options on the same scene, hold the characters, story action and framing constant so the viewer can compare the medium and visual treatment. Show the options together at the same scale.

Start the cast with one lineup image: all main characters side by side on a plain background, same ground line, in the chosen style. It fixes the style, the costumes and relative height in a single approved file. Crop each character's dedicated reference from it instead of generating them separately: the crops cost nothing and match exactly. Generate a separate card only for a state that the lineup does not show, using the lineup as its reference.

Give every character in the [register](../story-workflow/references/characters.md) a dedicated reference and link its states to the relevant board cards. Give recurring places and props from the [world register](../story-workflow/references/world.md) a reference card when several scenes show them. Review that coverage before handing the board off for the full illustration series.

Judge the study at reading size and thumbnail size. Record the medium, palette, proportions, lighting, and room for variation. Specify where detail belongs, which areas stay quiet, and which recurring props or silhouettes must stay recognizable. Point to a specific approved image and version when handing off. Present the board for approval unless the owner explicitly left the choice to you. If visuals are unavailable, label it a text-only draft.

For each scene, identify the visible subjects and their states, the exact reference versions, the action and details a reader must see, any reveal to hold back, the format, and any area needed for text. Express requirements as observable criteria. For example, a scene viewed in profile can require a brass-buttoned cap and a rust-red scarf.

Store the style's exact generator text in a file and point the style card's `prompt` field at it; the prompt composer uses that text and the card's study image for every render. Write characters' and world subjects' `prompt` fields in the generator's language next to their reader-language descriptions.

Save the current art book, its selected studies, and the [interactive board manifest](../story-workflow/references/artbook-board.md) with actual style options, character studies, and representative scenes. On revision, read the review for the current board version and use its comments and selected style. Give each style treatment a [stable ID and immutable revision](../story-workflow/references/style-dependencies.md). Maintain the inventory pointers for generated visual studies that follow the selected style. Flag scenes that depend on a missing or unresolved visual reference.
