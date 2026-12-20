# Design

## Context

A book folder already holds `brief/vNN.md` (free text), `manuscript/vNN.md` with
`## S01 | Heading | Image description` scene headings, optional `translations`, and
everything the illustration stages produce. `story-write` turns a brief into a
manuscript and then anchors scenes, in one step, with no defined questions, no rules
a draft is checked against, and no point where the owner signs off on the words.
The retro fixture shows what that costs: rewrites of the brief and manuscript, a
replaced style, regenerated scenes and a second book for a translation.

## Goals / Non-Goals

**Goals:** a pipeline from an idea to an approved manuscript in which every
assumption is asked, every rule is checkable, the owner chooses the concept and
approves the text, and illustration cannot start before that; translations that
stay one book; scripts that measure what can be measured; failures that a retro can
trace to a rule.

**Non-Goals:** an LLM-free story generator (the agent writes; scripts measure);
judging literary quality by script; enforcing the gate inside `compose_prompt.py` or
`generate.py` (would break scripted use on existing books); changing
`schema_version` or Studio.

## The pipeline

| Stage | Skill | Output | Check | Owner |
| --- | --- | --- | --- | --- |
| 1. Brief | `story-brief` | `brief/vNN.md` | `story_check.py brief` | answers questions, confirms |
| 2. Research (real place) | `story-research` | `references/setting-vNN.md` | rule R18 later | photos, corrections |
| 3. Concepts | `story-plan` | `plan/concepts-vNN.md` | - | chooses or merges |
| 4. Outline | `story-plan` | `plan/outline-vNN.md` | `story_check.py outline` | sees it if asked |
| 5. Draft + self-review | `story-write` | `manuscript/vNN.md`, `checks/manuscript-vNN.*` | `story_check.py report` | - |
| 6. Approval gate | `story-approve` | `manuscript_approval` | `approval.py check`, audit | reads the full text, approves |
| 7. Translation | `story-translate` | `manuscript/vNN.<lang>.md`, `translations` | `story_check.py translation` | approves each language |
| 8+. Illustration | existing skills | as before | gate checked first | chooses the style |

`story-workflow` lists stages 1-6 as "story stages" and the existing ones after the
gate. An existing manuscript skips research, concepts, outline and drafting, but the
owner still approves the text that is illustrated.

## Decisions

- **Separate skills per owner decision.** Brief, concepts and approval each end with
  the owner; research and translation have their own inputs. Separate skills can be
  run alone ("translate this book", "approve the text") and each carries its own
  lesson. Concepts and outline share `story-plan` because the outline follows
  directly from the chosen concept. Alternative: one big `story-write` - rejected,
  it hides the gates. Drafting and self-review stay in `story-write`, with its
  existing rules unchanged.
- **The brief is a checkable form.** Fixed English field names in
  `- **Field:** value` lines, a `Status:` line and an `## Open questions` section.
  `none` is an answer; `?`, `TBD`, `ask`, `unknown` or empty is not. Only
  `Status: confirmed` passes. This turns "ask, never assume" into something the
  script and a retro can see. Field values stay free text in the owner's language.
- **Read-aloud time, not word count, in the brief.** Owners think in minutes
  ("a five-minute bedtime story"). The script converts minutes into a word range per
  language with a slow, expressive read-aloud pace per language (en 110 wpm, ru 90,
  de 95, es 115, ...; default 100; `--wpm` overrides). The same table gives the
  estimated read-aloud minutes of a draft and the translation ratio.
- **Rules as data plus prose.** `story-rules.json` gives each rule an ID, key,
  `check` (`auto` or `judged`), `severity` (`must` or `should`) and `applies`
  (`always`, `journey`, `bedtime`, `real-place`, `franchise`, `retelling`,
  `outline`); `story-rules.md` repeats the table and explains how each is measured.
  A test keeps the two in sync. Conditions come from the brief (plot type and
  genre keywords for `journey`, occasion for `bedtime`, non-`none` Real places,
  Franchise requests and Retelling source) and from the presence of an outline.
- **Auto rules are simple and explainable.** Word count against the target (R02);
  average and longest sentence by age band, at most 5% over the maximum and none
  over 1.5x (R03); at least one dialogue paragraph (quotes or a leading dash, R10);
  a phrase of 4+ words repeated 3+ times in 2+ scenes (R11); every scene heading
  with an image description (R19); names from the brief with no capitalized
  look-alike (difflib ratio >= 0.75), accepting possessives and, outside English,
  inflected endings (R21); every outlined scene written within 0.5-1.5x its budget
  (R23). Headings, links and HTML comments are not read-aloud words.
- **Judged rules need evidence.** The agent writes
  `checks/manuscript-vNN.review.json` with `pass` and a `note` per judged rule.
  A missing verdict is `unscored`, which fails a `must` rule. A review made for
  another manuscript version is not used. The report scores
  `passed/applicable`, lists failed `must` and `should` rules, estimates the
  read-aloud minutes and exits 1 while a `must` fails. `--write` records
  `checks/manuscript-vNN.json` and `.md` once (never overwritten); the version is
  the manuscript's.
- **Approval binds the words, not the file.** `manuscript_approval` holds the
  manuscript path, `text_sha256` (SHA-256 of the parsed title, scene IDs, headings,
  image descriptions and paragraphs), `approved_on`, and optionally `approved_by`,
  `check`, `check_ok` and `note`. It is current while the manuscript the manifest
  points to has the same words: adding character links during scene anchoring, or
  rewrapping lines, keeps it; any change to the words, by an agent or a Studio edit,
  makes it stale. Translations carry their own approval in their entry.
  Alternative: hash the file bytes - rejected, scene anchoring adds links to the
  manuscript and would force a meaningless re-approval.
- **The gate lives in the skills and the audit.** Every illustration skill runs
  `approval.py check --primary` first and stops on a non-zero exit. The audit gets an
  `approval` section (`approved`, `partial`, `missing`, `stale`, `invalid`): stale
  or malformed approvals are problems; a missing approval is a warning when render
  receipts exist and a problem only with `--require-approval`, so every existing
  book and pinned consumer keeps its exit code.
- **Style is asked, not chosen.** The brief records the style source; `story-artbook`
  shows options and waits unless the owner explicitly left the choice to the agent.
  The workflow's old "otherwise choose within the brief" is removed.
- **Franchise requests become original creatures.** The brief records the request
  and the substitute; R15 (originality) and R16 (original creature, owner told)
  check it. R17 covers public-domain sources for retellings.
- **One book, several languages.** The brief lists languages; `story-translate`
  writes `translations` entries; `story_check.py translation` fails on different
  scene IDs, a missing image description, a word count outside the target, a
  read-aloud time outside 0.8-1.25 of the primary, long sentences, lost dialogue,
  names missing from or added to scenes (by the brief's per-language name forms) and
  look-alike names; it warns on per-scene drift and a lost refrain.
- **Retro integration.** The stage checklist reads the brief check, `plan/`,
  `checks/` and the approval; the known failure patterns gain a column with the rule
  or gate that now prevents each, plus the franchise lesson. `retro.py timeline`
  adds `renders_before_approval`: receipts created before `approved_on`, or all
  receipts when there is no approval.
- **Fixture.** `tests/fixtures/story/library/glim-trail` is invented (no personal
  data): a draft brief and a confirmed one, setting research, concepts, outline, a
  failing lullaby draft in a generic forest and a passing adventure draft, the
  agent's verdicts, and a Russian translation in the same book. It seeds the six
  lessons.

## Risks / Trade-offs

- Words-per-minute values are estimates; a parent who reads faster gets a shorter
  book. `--wpm` and the brief's minutes keep it adjustable.
- The name check is a heuristic; inflection handling is generic (vowel-led endings
  of up to three letters), so rare forms may need a brief note. It only flags
  capitalized look-alikes, so false positives stay visible and cheap.
- Judged rules depend on the agent's honesty; the note requirement and the owner's
  approval are the backstop, and a retro compares owner feedback with the report.
