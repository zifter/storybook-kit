# Design

## Context

The gates could only see text and hashes, so the fix has two halves: make a review of
the pictures produce a record a script can verify, and stop the generator from
copying the turnaround sheet's face in the first place.

## Decisions

- **The record lives next to the receipt.** `vNN.review.json` reviews one attempt's
  exact bytes (`image_sha256`), so a regenerated or reselected image has no review
  until it is reviewed. A selection without a receipt (legacy) keeps its record next to
  the image.
- **Independence by session, not by trust.** The receipt names the generating
  session; the record names the reviewer's. Equal sessions, or an unknown generator
  session, fail. Sessions are opaque strings from the host (`--session` or
  `$STORYBOOK_SESSION`), because no host-neutral session ID exists. This cannot prove
  independence against a dishonest agent, but it makes a self-review explicit and
  visible instead of the default.
- **Blind first, enforced by the tool.** `start` writes faces and hands with no plan
  and no checks; `compare` refuses until they are described, then adds the plan. A
  reviewer that edits the JSON by hand can skip this, but the default path anchors on
  the image, not the prompt.
- **Observations beat verdicts.** A hands entry with a mirrored copy, an unclear
  left/right, a wrong palm side or a finger count other than five fails even when its
  verdict says pass; a face with `same_as` fails even when it matches its label. The
  cross-scene `faces` check counts normalised (brows, gaze, mouth) tuples, so the same
  face under different labels is caught. Tilt is recorded but not counted: the same
  face at another angle is still the same face.
- **Only the owner overrides.** An override names the check (a `checks.json` line,
  `faces:<id>`, `faces:<id>:repeat`, `hands:<id>` or `verdict`), `by: "owner"` and a
  note. An agent cannot waive its own failure.
- **Thresholds.** Face repetition fails at more than three scenes, or three or more
  over 30% of the character's reviewed scenes: two scenes sharing a face is normal
  (a calm face at the start and the end). Emotion families fail above 40% per
  character (50% for the whole book) or four in a row.
- **Identity versus expression in the prompt.** The turnaround sheet stays the
  identity input with "do not copy the facial expression or head tilt"; the expression
  sheet becomes an input (role `expressions`) with the row to use; the emotions leave
  MUST SHOW for a `FACES AND BODY` block after the characters so the generator reads
  them next to the people. The composition change makes new attempt folders, as any
  prompt change does.
- **Hands by keywords.** A character needs hands when a sentence of the render brief or
  Must show names them with a hands word (English and Russian stems), or when their own
  `Emotion:` body language has one. False positives only ask the reviewer for one more
  hands entry; the frozen `checks.json` `people` list is what the audit checks against.
- **Neutral confirmation is required, not inferred.** No script can judge a face; the
  owner confirms it at the cast approval and the flag records that. Old approvals
  become `unconfirmed` so the render gate asks again.

## Risks

- Books in progress fail `--release` until their selected images are reviewed. This
  is the requested behaviour; the CHANGELOG says so.
- Keyword lists for hands and families are heuristics; both are data and tests cover
  the reported cases.
