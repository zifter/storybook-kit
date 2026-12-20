# Retrospective format

## Stage checklist

| Stage | Evidence to read | Ask |
| --- | --- | --- |
| `intake` | `brief/` versions, `story.md`, first comments, notes; `story_check.py brief` result | Was the brief confirmed (`Status: confirmed`, no open questions) before writing? Were the genre, plot type, reader age, read-aloud time, setting, real places, franchise requests, languages, names and style source asked, not assumed? |
| `story` | `plan/` concepts and outline, `manuscript/` versions, `checks/` reports, scene spec versions, text comments, `manuscript_approval`, `text_feedback_after_renders`, `renders_before_approval` | Did the owner choose a concept? Did the self-review pass every `must` rule, and which rules did the owner's feedback hit anyway? Why was each version replaced? Was the full text approved before images were made? |
| `references` | `references/setting-*.md`, `references/` versions, `world/index.json`, comments on places | Is the setting a real place? Was it researched before the text described it, and do the scenes use those details? |
| `style` | `artbook/` versions, boards and reviews, `style_changed` | Who chose the style? Did the owner have a reference image? How many renders used a style that was later replaced? |
| `characters` | `characters/index.json`, character cards and their review comments, character jobs | Did characters drift between scenes or need redraws? Was a lineup approved before scenes? |
| `imagegen` | receipts per job, `scene_regenerations`, `*_failed_calls`, variant comments | Why was each rejected attempt rejected: process (wrong input) or generator (bad output)? |
| `audit` | `audit` in the timeline, editions | Did the audit or build fail, and was it run before the owner saw the book? |
| `translation` | `translations`, `.<lang>.` files, `checks/manuscript-*.<lang>.json`, `split_translation` | Is every language part of one book? Do translations share scene IDs, names and length (`story_check.py translation`)? Was each translation approved? |
| `other` | anything else | Use only when no stage fits. |

## Known failure patterns

These came from real books and are the first things to check.

| Pattern | Signal | Root cause to look for | Kit rule that should have caught it |
| --- | --- | --- | --- |
| Wrong genre or plot type (a lullaby/song when the owner wanted an adventure) | brief and manuscript rewritten early, first comment rejects the premise | Intake did not confirm genre and plot type | `story-brief` Plot type asked and confirmed; story rule R01 |
| Generic setting instead of a real place (a pine forest instead of a named trail) | references and manuscript revised for the setting | No real-location reference step | `story-research` before writing; story rule R18 |
| Style chosen without asking, replaced by the owner's reference | `style_changed`, renders in the first style rejected | No style-intake step | brief Style reference; `story-artbook` waits for the owner's choice |
| Images made before the text was approved | `text_feedback_after_renders`, `renders_before_approval`, `undated_receipts` | No text approval gate before rendering | `story-approve` gate; `approval.py check --primary`; audit `--require-approval` |
| Two books instead of one with a language switch | `split_translation` | Languages not checked at intake; translations not used | brief Languages; `story-translate` |
| A franchise character in the story (the owner asked for a Pokémon) | comments or notes about the creature, a renamed companion between manuscript versions | Franchise request taken literally | brief Franchise requests; story rules R15 and R16: an original creature in that spirit |
| Real-person likeness asked after the renders (the characters should look like the family; a parent added to the cast) | manuscript versions after the first render (`version:manuscript` events), character references redone, scenes redrawn | Cast and likeness not asked at intake; no cast approval before scenes | brief Cast and Likeness; story rule R24; `story-artbook` turnaround sheets and line-up; `approval.py check --cast` |
| The same face in every scene (one smiling expression throughout) | owner comments on faces (`comment_themes`), scenes redrawn for expression, the audit's `emotions`, `review` and `faces` findings | The turnaround sheet was not neutral and was passed as the only character input; the specs' emotions never reached the generator or the reviewer; no per-image review record | neutral turnaround faces (`story-artbook`, `approval.py record --cast --neutral-confirmed`); the expression sheet attached with the emotion's row and a FACES AND BODY block (`compose_prompt.py`); `story-write` `Emotion:` lines; the fresh-eyes review record (`story-review`); audit `emotions`, `review`, `faces`, `--release` |
| Same face returns after a fix pass (the owner complains again) | `recurring_complaint` on faces: owner comments about faces after a kit or spec fix | The fix changed the text (emotion labels, an emotion map) but nothing checked the pictures; synonyms (puzzled, curious, thinking) drew one face | expression families in the audit's `emotions`; the observed faces of the review records and the audit's `faces` section; the gate `--release` (a catalog pins `--release`, not only `--require-catalog`) |
| Hands drawn wrong or mirrored (two copies of one hand, unclear left and right, wrong finger count) | owner comments on hands (`comment_themes`), the review records' `hands` entries | No hands check anywhere: the prompt did not ask for distinct hands and no reviewer looked | hands lines in FACES AND BODY and the `hands` checks (`compose_prompt.py`); the hands checklist of the fresh-eyes review; audit `review` |
| A first attempt abandoned and restarted as another book | `related_book` | The new request was started as a new book instead of a new brief version | `story-workflow` legacy and cast-change routes; a new brief version |

When a book followed the story pipeline, read its `checks/` reports too: a rule
that passed in the self-review but was hit by the owner's feedback is a finding
about that rule (too loose, or judged without evidence).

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
  sibling book); `#<id>` names a comment. `retro.py check` fails when a path does not
  exist.
- A proposal's `file` must exist in the Kit unless the proposal sets
  `"new_file": true`.
- Keep private names out of the summary and the report; a saved `--output` timeline
  can contain them (job IDs, comments), so do not share it.
- `cost` values are non-negative counts; `rewrites` and `regenerations` are summed by
  `aggregate`; other count keys (such as `books`) and a free-text `note` are allowed.
- Every proposal names a `story-*` skill, a file inside that skill's folder and at
  least one finding; every finding's `proposals` exist. Unknown keys are ignored.
