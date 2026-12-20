# Design

## Studio reports the Kit's own checks

Studio must not grow a second opinion about approvals or stages. `kit.py` imports the
skills that ship in the same plugin folder (`story_text`, `approval`, `story_check`)
and runs `audit_project.py --quiet` as a subprocess, with and without
`--require-approval`, in parallel and only when the overview asks for it
(`/api/audit`), so the page renders without waiting and can show a loading, error and
retry state. Statuses keep the Kit's words: approval `approved`, `missing`, `stale`,
`invalid`; stage statuses from `story_check.py status`. Studio adds `unknown` only when
a check cannot run. It never writes `manuscript_approval` or `cast_approval`; the
overview names the skill and command the agent uses after the owner answers.

## Comparing text as it is read aloud

The comparison uses `story_text.parse_manuscript`, the parser behind the approval
digest, so link syntax, emphasis, comments and line wrapping never count as changes.
A built edition is read from its `edition.json` scenes when there is one, otherwise
from the `<section id="S01">` headings and paragraphs of its HTML (embedded previews).
The parsed edition is cached by path, size and modification time, because embedded
previews can be tens of megabytes. The source version is `edition.json` `source` when
present, otherwise the newest manuscript version with the same words, otherwise
"source unknown"; file dates are shown but never used to infer freshness.

Paragraphs are aligned with `difflib.SequenceMatcher`; changed paragraphs get a word
diff (`<del>`, `<ins>`). On narrow screens the two columns stack, each side labelled.

## Versions

Versions of one language are the numbered files next to its current manuscript:
`vNN.md` for the primary language (or `vNN.<primary>.md`), `vNN.<lang>.md` for a
translation. Files such as `v03-review.md` are not versions. An earlier version opened
through `/materials/` gets an "Earlier version" banner and is read-only; the current
file stays editable as before.

## Standalone edition and raw files

The standalone page reuses the sanitising edition renderer (no scripts, only safe
tags), resolves images to `/materials/...` inside the book, and is served with
`default-src 'none'; img-src 'self' data:`. Raw files keep `sandbox` without
`allow-scripts`; adding `img-src 'self'` lets an exported HTML file show its own
images. Links between languages inside an edition are mapped to the Studio route of
that language instead of the raw file.

## Receipts

`/storybook/<book>/scenes/<S>/attempts/<vNN>` reads only
`renders/<s>/attempts/vNN.json` of that scene (validated version, file confined to the
book). JSON stays unavailable through `/materials/`, so no arbitrary JSON is exposed.
Checks named by the receipt are shown when they are inside the book.

## Scene comparison

Server-rendered, so links are shareable: A defaults to the selected attempt (or the
selected image without a receipt), B to the newest other image; `?a=&b=` pick any two.
The spec is a sticky aside on wide screens and a folded disclosure on narrow ones.

## Drafts, feedback and language

Drafts live in `localStorage` per book and target (receipt, scene, paragraph, art-book
card) and are cleared when the comment is saved; a reload after selecting a variant
therefore keeps them. Each control has its own status element. Language: views that
exist per language put `?lang=` on the tree links and remember the last language per
book; other pages add it to those links in the browser. Scene: links marked
`data-keep-scene` carry `#scene-S07` of the scene in view, which the target page
resolves to its own heading or section.

## Cast

The line-up is the board card with an ID from `approval.LINEUP` (`lineup`,
`cast-lineup`, `height-lineup`) or a legacy ID (`family-height`, `scale`). Character
cards ending in `-expressions` are expression sheets; other character cards are
turnaround sheets. Each card shows whether its image is covered by `cast_approval`,
changed since, or not in it, and comments from reviews of earlier board versions.
