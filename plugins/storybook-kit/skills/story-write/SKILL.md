---
name: story-write
description: Write an illustrated story manuscript or anchor illustration scenes in an existing text. Draft a new story from its brief and outline, self-review it against the story rules with a scored report, and revise. Use for picture books, personal stories, and chapter illustration plans.
---

# Write the story

## At a glance

- **Needs:** a confirmed brief, the chosen concept and the outline (or the owner's text).
- **Stop when:**
  - `story_check.py report` exits 1: a `must` rule fails or a prerequisite is missing.
  - a word needs to change after approval: that is a new version and a new approval.
- **Leaves:** `manuscript/vNN.md`, `checks/manuscript-vNN.json`; after approval, the registers and scene specs.

Work in the [project format](../story-workflow/references/project.md). Take the reader, language, format, length and cast from the confirmed brief; never infer a missing one, ask. A new story needs a confirmed [brief](../story-brief/SKILL.md), the [setting research](../story-research/SKILL.md) for a real place and a chosen concept and beat sheet from [planning](../story-plan/SKILL.md); if one is missing, do that stage first.

`<skill-dir>` is the folder that holds this SKILL.md. Its scripts need Python 3.11 or
newer (`python3 --version`).

## Draft

For a new story, give the protagonist a concrete desire and an obstacle. Make an early attempt change the situation and let the ending follow from a choice or an earlier detail. Read for rhythm and trim narration where an action or an illustration carries the moment.

Follow the beat sheet: one `## S01 | Heading | Image description` section per outlined scene, in its order, close to its word budget. Use exactly that form (level two, both fields filled, text under each heading) and no other heading between scenes: approval and the edition must read the same words, so story rule R19 and the edition build reject anything else with its line number. HTML comments are editorial notes; they never reach an edition. Apply the [story rules](references/story-rules.md) while writing: the brief's plot type and tone, the child hero who chooses and solves, read-aloud rhythm with some dialogue and a refrain, safety and a kind resolution, a calm landing for bedtime, the researched setting, original characters (an original creature for any franchise request), names exactly as in the brief, and the target length.

For a personal memory, find a recognizable detail that affects what happens. Preserve supplied facts in a factual retelling. For a fictional retelling, invent within the freedom the user gave you, from a public-domain source.

For an existing manuscript, preserve its wording and order of reveals unless adaptation was requested. Cite the author and edition when selecting a source. Ask for an excerpt if the specific edition matters and it is unavailable.

Save each draft as the next `manuscript/vNN.md`; never overwrite a version. Point `artifacts.manuscript` at it.

## Self-review

Before the owner sees a new draft, review it against every rule. Write your verdicts for the judged rules to `checks/manuscript-vNN.review.json` ([format](references/story-rules.md#the-review-file)), each with a note that names the scene, then run:

```sh
python3 <skill-dir>/scripts/story_check.py report library/<book-id> --write
```

It measures the automatic rules (word count against the target for the language and its 20% margin, estimated read-aloud minutes, sentence length for the age, dialogue, refrain or a short call, scene headings, names, scene budgets), adds your verdicts, prints the score and writes `checks/manuscript-vNN.json` and `.md`. It exits 1 while any applicable `must` rule fails or has no verdict, or while a prerequisite of a new story is missing (`prerequisites`: a confirmed brief that the pointer resolves to, the setting research for a real place with its sources, a concept with `## Choice`, an outline whose scenes are the manuscript's in the same order; `Text: supplied` needs only the brief), and lists a malformed review file under `review_problems`. The report records the hash of every input in `inputs`; when the brief, outline, setting, concepts or review change later, the approval and the audit treat the report as stale. Revise as a new manuscript version and check again until it passes; explain any `should` rule you leave failing. Be strict in the verdicts: a rule you cannot quote evidence for has not passed.

When only a verdict changes (the text is the same), run `report --write` again: it replaces the report for the same manuscript bytes and refuses for a changed text. When the owner keeps a measured result the rules would fail, such as a text a little longer than the read-aloud time, record an [owner override](references/story-rules.md#owner-overrides) in the review file instead of cutting the text.

Then go to the [approval gate](../story-approve/SKILL.md). Do not anchor scenes for illustration, find visual references or render before the manuscript is approved.

## Anchor scenes (after approval)

Once the manuscript is approved, build the [character register](../story-workflow/references/characters.md) from the current text. Link character mentions to state cards throughout the working manuscript. Record the visible cast and their states for every scene in the register and scene briefs.

In the same pass, build the [world register](../story-workflow/references/world.md): every place, building, recurring prop and lasting condition whose presence or look changes during the story, with its initial state and the scenes where it changes. Record the time of day of every scene there, including scenes set indoors.

Choose moments where the picture adds something the reader can see. For each scene, record the exact anchor and separate placement, a single visible action, what is already known, and any detail reserved for a later reveal. Check the physical continuity of the action and the page turn. Several scenes can share a paragraph.

Write each `scenes/<S>/spec-vNN.md` with the sections the prompt composer reads: `## Anchor` (the exact words of the scene the picture shows, copied from the approved text; the composer stops when they are not there), `## Render brief` (the framing and the single visible action, in the generator's language), `## Must show` and `## Must not show` (observable criteria, for example `only the wolf's two yellow eyes are visible in the bushes, not the wolf`). Notes for people go under `## Notes`, `## Placement`, `## Reveal`, `## Known` or `## Text area`; any other section is named as not read.

```markdown
# S03 spec v01

## Anchor

> The wolf blew the hut away.

## Render brief

Low angle across the meadow: the wolf, cheeks puffed, and straw flying off the hut.

## Must show

- Emotion: Wolf — gleeful; cheeks puffed, eyes squeezed shut
- straw in the air, the hut's frame bare

## Must not show

- Wolf with the default grin of his turnaround sheet; any expression other than gleeful
- the hut intact
```

Give every visible character an explicit emotion and body language taken from the text of that scene, as one `## Must show` bullet each: `- Emotion: Lev — proud; chin up, fists on hips, grinning at Dad` (`Emotion: <name> — <emotion>; <body language>`). Read the emotion from what happens and what is said, not from the character's usual mood, and let it change across the book. Add a `## Must not show` bullet per visible character that names the character and rules out the default sheet expression, for example `- Lev with the default smile of his turnaround sheet; any expression other than proud` (a bullet that only says "no exaggerated expressions" does not count). The audit's `emotions` section checks both, and counts labels that draw the same face as one ([expression families](references/expression-families.json): puzzled, curious, thinking and wondering are one face), so vary the face, not the word. When a character's hands do something (push, hold, carry, point), say so in the render brief or the body language: the prompt composer then asks for a distinct left and right hand and the review checks them. Carry the brief's Avoid items that a picture could break (a snake in the grass, a dark wood) into the scene's Must not show (story rule R26). Keep the anchor, placement and reader-language notes above them. Plan the cover as its own scene-like asset with room for the title rather than reusing the first spread. Assign a [stable scene ID](../story-workflow/references/project.md#scene-identity-and-reading-order) once and record order separately from the ID.

Linking character mentions keeps the approval: it covers the read-aloud words, not links, comments or line wrapping. Any change to the words themselves needs a [new approval](../story-approve/SKILL.md#after-approval).
