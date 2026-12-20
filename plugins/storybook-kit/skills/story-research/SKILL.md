---
name: story-research
description: Research a real place before a story is written about it. Collect factual landscape details (terrain, plants, landmarks, animals, light, season) into references/setting-vNN.md so the story uses the real setting instead of a generic one. Use when the brief names a real trail, city, beach, park or building.
---

# Research a real setting

## At a glance

- **Needs:** a confirmed brief that names a real place.
- **Stop when:**
  - no source can be found for a fact the story needs: ask the owner.
  - sources contradict each other: record both and ask.
- **Leaves:** `references/setting-vNN.md` with sources, linked as `artifacts.setting`.

A story set in a real place must look and read like that place. A generic setting
is a failure the owner notices at once (a real lesson: a generic pine forest was
written and drawn instead of the real trail). Research comes **after the brief is
confirmed and before the concepts**.

## When

The confirmed [brief](../story-brief/references/brief.md) lists something other
than `none` under Real places. Research every named place the story visits. For an
invented place, skip this stage.

## Identify the place first

Several places can share a name (two trails called after the same goddess on one
island). Before collecting, search the name and, when sources show more than one
place, ask the owner which: a map pin, the start point, the district. Write the
answer in the `Place` line (where it is, where the route starts) and the other
places of that name in `Not here`. Never copy a place from the Kit's examples: they
are invented.

## Collect

Use the sources the session can reach: the owner's photos and words first, then
official pages (park, trail or city authority), guidebooks, encyclopedias and
well-known travel descriptions. Collect only what a child would see, hear or feel:

- **Place**: where it is; where the route starts and ends; length and how long it
  takes, if it is a route.
- **Terrain**: ground, slopes, path surface, water, rocks; colours.
- **Plants**: the common plants a picture would show, by their everyday names, with
  the season they look like that.
- **Landmarks**: signs, ruins, towers, bridges, viewpoints, buildings, in route order.
- **Animals**: what is commonly seen, and anything to keep out (dangerous animals
  are a safety question for the story rules).
- **Light and weather**: sun, shade, wind, time of day, season.
- **Not here**: things that would be wrong in this place (a pine forest at night,
  snow, a river). This list prevents the generic setting.

Record each source by title and URL, or "owner's photo"/"owner's words", one bullet
each under `## Sources`. The owner's photos of the place are listed first; store them
in the book only if the owner agrees and no person can be recognised in them. If a fact
cannot be confirmed, mark it `unverified` or leave it out; never fill a gap with a
generic landscape. If the sources are not reachable, ask the owner for photos or a
description before writing.

## Write

Write `references/setting-vNN.md` (the next free number; never overwrite) with the
sections above as `- **Place:** ...` lines (or `## Place` sections), `## Sources`,
and `## Use in the story`: which details belong to which planned stage of the story.
Point `artifacts.setting` in `project.json` at it, then check it:

```sh
python3 <skill-dir>/../story-write/scripts/story_check.py setting library/<book-id>
```

It fails when a section is empty or missing, `## Sources` lists nothing, or there is
no `## Use in the story`. (`<skill-dir>` is the folder that holds this SKILL.md; the
script needs Python 3.11 or newer.) The world register (stage 7, after approval)
adds the place when scenes are anchored; the art-book and reference stages reuse
this file for the visual references of the place.

The story rules check the result: [R18](../story-write/references/story-rules.md)
requires that the scenes use these details and contradict none of them.
