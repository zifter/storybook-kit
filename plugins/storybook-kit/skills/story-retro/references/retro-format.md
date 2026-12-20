# Retrospective format

## Stage checklist

| Stage | Evidence to read | Ask |
| --- | --- | --- |
| `intake` | `brief/` versions, `story.md`, first comments, notes | Were the genre, plot type, reader age, setting, languages, style source and approval points confirmed with the owner before writing? |
| `story` | `manuscript/` versions, scene spec versions, text comments, `text_feedback_after_renders` | Why was each version replaced? Was the text approved before images were made? |
| `references` | `references/` versions, `world/index.json`, comments on places | Is the setting a real place? Was it researched before the text described it? |
| `style` | `artbook/` versions, boards and reviews, `style_changed` | Who chose the style? Did the owner have a reference image? How many renders used a style that was later replaced? |
| `characters` | `characters/index.json`, character cards and their review comments, character jobs | Did characters drift between scenes or need redraws? Was a lineup approved before scenes? |
| `imagegen` | receipts per job, `scene_regenerations`, `*_failed_calls`, variant comments | Why was each rejected attempt rejected: process (wrong input) or generator (bad output)? |
| `audit` | `audit` in the timeline, editions | Did the audit or build fail, and was it run before the owner saw the book? |
| `translation` | `translations`, `.<lang>.` files, `split_translation` | Is every language part of one book? Do translations share scene IDs? |
| `other` | anything else | Use only when no stage fits. |

## Known failure patterns

These came from real books and are the first things to check.

| Pattern | Signal | Root cause to look for |
| --- | --- | --- |
| Wrong genre or plot type (a lullaby/song when the owner wanted an adventure) | brief and manuscript rewritten early, first comment rejects the premise | Intake did not confirm genre and plot type |
| Generic setting instead of a real place (a pine forest instead of a named trail) | references and manuscript revised for the setting | No real-location reference step |
| Style chosen without asking, replaced by the owner's reference | `style_changed`, renders in the first style rejected | No style-intake step |
| Images made before the text was approved | `text_feedback_after_renders` | No text approval gate before rendering |
| Two books instead of one with a language switch | `split_translation` | Languages not checked at intake; translations not used |

## Report

`retro/<YYYY-MM-DD>.md`, in the user's language:

1. Title with the book title and ID; date; status (`finished`, `abandoned`,
   `in-progress`); inputs; link to the summary JSON.
2. **Summary**: two or three sentences and a table by stage with the signal and the cost.
3. **Findings**: `F1`, `F2`, ... each with what happened, evidence, root cause, cost
   and the proposal IDs.
4. Things that went wrong but are not process problems.
5. **Proposed changes to the kit**: `P1`, `P2`, ... each with the file, a diff or
   replacement text, and the expected effect. State that nothing was applied.

## Summary JSON

`retro/<YYYY-MM-DD>.json`, checked by `retro.py check` and read by `retro.py aggregate`:

```json
{
  "schema_version": 1,
  "book": "trail-hike",
  "date": "2026-12-20",
  "status": "finished",
  "report": "retro/2026-12-20.md",
  "inputs": ["owner-notes.md"],
  "findings": [
    {
      "id": "F1",
      "stage": "intake",
      "title": "A lullaby instead of a hiking adventure",
      "what_happened": "...",
      "evidence": ["brief/v01.md", "studio/comments.json#m1"],
      "root_cause": "...",
      "cost": {"rewrites": 1, "regenerations": 0, "note": "..."},
      "proposals": ["P1"]
    }
  ],
  "proposals": [
    {
      "id": "P1",
      "skill": "story-workflow",
      "file": "plugins/storybook-kit/skills/story-workflow/SKILL.md",
      "change": "the exact text or diff",
      "effect": "...",
      "findings": ["F1"]
    }
  ]
}
```

- `stage` is one of `intake`, `story`, `references`, `style`, `characters`,
  `imagegen`, `audit`, `translation`, `other`.
- `evidence` paths are relative to the book folder (`../<other-book>/...` for a
  sibling book); `#<id>` names a comment.
- `cost` values are non-negative counts; `rewrites` and `regenerations` are summed by
  `aggregate`; other count keys (such as `books`) and a free-text `note` are allowed.
- Every proposal names a `story-*` skill, a file inside that skill's folder and at
  least one finding; every finding's `proposals` exist. Unknown keys are ignored.
