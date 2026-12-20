# Story rules

Every new story is checked against these rules before the owner sees it. The
machine-readable list is [story-rules.json](story-rules.json); keep both in sync.
`story_check.py report` measures the `auto` rules and reads the agent's verdicts
for the `judged` rules from `checks/manuscript-vNN.review.json`.

- **check**: `auto` is measured by the script; `judged` needs a verdict with a
  note that quotes or names the scene.
- **severity**: every applicable `must` rule passes before the text is shown for
  approval. A failed `should` rule is reported; fix it or say why not.
- **applies**: `always`, or only when the [brief](../../story-brief/references/brief.md)
  asks for it: `journey` (plot type or genre is an adventure, journey, quest or
  hike), `bedtime` (occasion or plot type is bedtime or a lullaby), `real-place`
  (Real places is not `none`), `franchise` (Franchise requests is not `none`),
  `retelling` (a Retelling source is given), `outline` (the book has a beat sheet).

| ID | Key | Check | Severity | Applies | Rule |
| --- | --- | --- | --- | --- | --- |
| R01 | `brief-match` | judged | must | always | Matches the confirmed brief: plot type, genre, setting, tone, reader and occasion |
| R02 | `length` | auto | must | always | Word count no more than 20% outside the target range for the language (R25 checks the range itself) |
| R03 | `sentence-length` | auto | must | always | Average and longest sentences within the age band |
| R04 | `vocabulary` | judged | must | always | Vocabulary a child of the age knows; each new word explained by the picture or context |
| R05 | `desire` | judged | must | always | The child hero wants something concrete, shown in the first scenes |
| R06 | `obstacle` | judged | must | always | A real obstacle stands between the hero and the goal |
| R07 | `active-hero` | judged | must | always | The hero makes at least two active choices and solves the main problem, not an adult |
| R08 | `progress-beats` | judged | must | journey | Journey or quest structure: setting off, two or more visible stages, a turn, arrival and return or ending |
| R09 | `read-aloud` | judged | should | always | Read-aloud rhythm: varied sentences, sound words, page-turn hooks |
| R10 | `dialogue` | auto | should | always | At least one line of dialogue |
| R11 | `repetition` | auto | should | always | A repeated phrase or refrain (4+ words, 3+ times, in 2+ scenes), or a short call or sound the child can join in (a 1-3 word sentence in 3+ scenes) |
| R12 | `safety` | judged | must | always | No real fear for the age: danger is brief, safety is near, no injury, loss, death or cruelty on the page; no unsafe behaviour a child might copy unless an adult makes it safe on the page |
| R13 | `kind-resolution` | judged | must | always | Conflicts end kindly: understood, helped or forgiven, not humiliated or punished |
| R14 | `calm-landing` | judged | must | bedtime | Bedtime landing: the last scene slows down and ends safe, warm and quiet |
| R15 | `originality` | judged | must | always | Original: no copyrighted characters, plots, names or text, no quotes from modern books, songs or shows |
| R16 | `franchise` | judged | must | franchise | A requested franchise creature became an original creature with its own name, look and ability, and the owner was told |
| R17 | `public-domain` | judged | must | retelling | A retelling follows a public-domain source cited in the brief and uses none of a modern adaptation's inventions |
| R18 | `real-setting` | judged | must | real-place | A real place uses the researched setting details and contradicts none of them |
| R19 | `scene-headings` | auto | must | always | Every scene has a heading with an image description |
| R20 | `visible-action` | judged | must | always | Every scene has one visible action a picture can show |
| R21 | `names` | auto | must | always | Names spelled as in the brief and the character register, with no look-alike variants and no recurring name missing from the brief |
| R22 | `facts` | judged | must | always | Consistent facts: who is present, objects, counts, colours, time of day |
| R23 | `scene-budget` | auto | should | outline | Every outlined scene is written and within half to one and a half times its word budget |
| R24 | `cast` | judged | must | always | The cast matches the brief: everyone on the page is in the brief's Cast, and nobody in it is left out without a reason |
| R25 | `length-target` | auto | should | always | Word count within the target range for the language |
| R26 | `boundaries` | judged | must | always | Every item of the brief's Avoid list is respected in the text and the image descriptions, including things a picture might add |

## Profiles

Not every book is a child-led quest. The brief's optional `Profile` names the kind of
book, and the rules listed for it become **advice**: they are still measured or
judged and shown in the report, but a failure does not block approval. Every other
rule stays a gate, and safety (R12), originality (R15), sources (R16-R18), scene
headings (R19), names (R21), facts (R22), the cast (R24) and the Avoid list (R26)
are gates in every profile. Ask the owner which constraint may move before pitching;
when the brief and a gate conflict, stop and ask instead of writing around it.

| Profile | Advisory rules | Use for |
| --- | --- | --- |
| `narrative` | none | A child hero with a goal, an obstacle and choices (the default) |
| `lyrical` | R05, R06, R07, R08, R10 | A lullaby, poem or song: mood, rhythm and images instead of a plot |
| `explanatory` | R05, R06, R07, R08, R10, R11 | Nonfiction that explains how something works or why |
| `memoir` | R05, R06, R07, R08, R10 | A true family memory told to a child |
| `supplied` | R01-R11, R13, R14, R20, R23, R25 | The owner's own text, kept word for word (`Text: supplied` sets it) |

Languages written without spaces between words (`zh`, `ja`, `ko`, `th` and others)
cannot be counted reliably: R02, R03, R11 and R25 are then scored from the review
file's verdict on a timed reading aloud instead of the automatic count.

## How each rule is measured

**R01 Brief match.** Read the confirmed brief next to the draft. The plot type is
the one the owner chose: an adventure hike is not a lullaby, even when the book is
read at bedtime (a real lesson: a lullaby was written when an adventure hike was
wanted). Bedtime changes the landing (R14), not the plot.

**R02 and R25 Length.** The brief gives a read-aloud time; the script turns it into
words per language at the pace of a parent reading a picture book aloud to a child
of about five: calmly, with page turns and a look at each picture.

| Language | Words per minute |
| --- | --- |
| `en`, `fr`, `it`, `pt` | 130 |
| `es` | 135 |
| `de` | 115 |
| `ru`, `uk`, `be`, `pl`, `cs` | 105 |
| other | 120 |

The table is calibrated on an owner-approved Russian bedtime story of about 1,070
words that reads in 5-10 minutes; the other languages keep the same reading time for
the same story. It is an estimate: ask the owner how long a book they already read
aloud takes, and record the measured pace in the brief's optional `Read-aloud pace`
(`110`, or per language `ru 105, en 130`). `--wpm` overrides both for one run.
`story_check.py target --minutes 5-7 --language en ru` prints the ranges. Headings
are not counted; the text under them is.

R25 (`should`) passes inside the target range; otherwise its note says how far
outside, for example `over by 24 words (about 0.2 min)`. R02 (`must`) fails only
when the count is more than 20% outside the range: a text a little long for the
owner's time is a conversation with the owner, not a rewrite. When the owner keeps
a length outside the range, record an [owner override](#owner-overrides).

**R03 Sentence length.** By the youngest reader age in the brief (or the catalog
`age`): average and longest sentence, in words.

| Age up to | Average at most | Longest |
| --- | --- | --- |
| 3 | 8 | 12 |
| 5 | 10 | 16 |
| 7 | 12 | 20 |
| 9 | 14 | 25 |
| 18 | 18 | 35 |

At most 5% of the sentences may be longer than "Longest", and none longer than one
and a half times it.

**R04 Vocabulary.** Concrete, everyday words for the age. A new word (a plant, a
landmark) appears where the picture shows it or the sentence explains it; no more
than a few per book. No idioms the child cannot picture.

**R05-R07 Hero.** The child hero (usually the reader's age) wants something
concrete and visible ("reach the top and see the whole bay"), not a feeling. The
obstacle is real for the story world. The hero makes at least two active choices
(chooses the path, helps a friend, tries again) and the solution comes from the
hero: an adult may be present, keep the child safe and let the child lead, but does
not solve the problem.

**R08 Progress beats.** When the brief asks for a journey, quest or adventure, the
outline and the text show: setting off with a goal; at least two stages the reader
can see (landmarks, terrain, weather changing); a turn or low point; arrival; and
the way home or a clear end. Each stage is its own scene.

**R09-R11 Read-aloud.** Mix short and longer sentences; use sound words and names
the child can join in on; end a spread on a question or a turn so the page turn
pays off. Include dialogue (R10) and a short refrain the child can say along (R11),
unless the brief rules them out; then explain the exception in the verdicts. A
refrain is a phrase of four or more words repeated three times in two scenes or
more (also in a one-scene book, which therefore needs a call), or a short call or sound (a sentence of one to three words, such as a
creature's "Glim-glim!") repeated in three scenes or more.

**R12-R14 Safety.** Fear stays at the level of the age: a surprise, a short
problem, never an injury, a lost parent, death, cruelty or a threat that lasts past
the page. Think too about what a child may copy: a cliff edge, a ride on a
stranger's shoulders, a hike after dark, a swim alone. It is fine when an adult
makes it safe on the page (holds the hand, stays back from the edge, carries a
torch); say so in the verdict. A conflict ends kindly (R13). For bedtime (R14) the last scene lowers the
energy: slower sentences, quiet sounds, warmth and safety, home or sleep.

**R15-R17 Originality and sources.** Invent the characters, names, plot and text.
If the owner names a franchise character or creature (for example a Pokémon),
invent an original creature in that spirit: its own name, look, ability and call;
write the substitution into the brief's Franchise requests and tell the owner why
(R16). A retelling follows a public-domain source: a traditional folk tale or a
text whose author died more than 70 years ago (check the rule for the reader's
country), cited in the brief's Retelling source; do not reuse names, songs or scenes
invented by a modern film or book adaptation (R17).

**R18 Real setting.** When the brief names a real place, the setting comes from the
[research file](../../story-research/SKILL.md) (`references/setting-vNN.md`): its
terrain, plants, landmarks and light appear in the scenes, and nothing in the text
contradicts them. A generic setting is a failure (a real lesson: a generic pine
forest was used instead of the real trail).

**R19-R20 Picture-friendly.** Every scene heading is `## S01 | Heading | Image
description` and the description names what the picture shows. Every scene has one
visible action (climbing, pointing, pouring water), not only thoughts or talk.

**R21-R22 Consistency.** Names are spelled as in the brief's Names field and the
[character register](../../story-workflow/references/characters.md) (`name` and
`aliases`). The script flags capitalized look-alikes (`Leva` for `Lev`), accepts
inflected forms outside English (`Глима` for `Глим`), and fails on a name that
recurs inside sentences in two scenes or more but is in neither list, such as a
creature invented at the planning stage: add it to a new brief version with its
form per language. A rare spelling of such a name (`Шуршанчик` once,
`Шуршунчик` often) is a look-alike too. A capitalized word that only opens a
sentence and occurs once ("Dead end?" next to `Dad`) is listed in the note, not
failed. Words from the brief's Real places, Setting, Companions, Cast and Real
people are known. Facts stay the same across scenes: who is present, what they
carry, counts, colours and the time of day.

**R23 Scene budget.** With a beat sheet, every outlined scene exists and stays
within half to one and a half times its word budget, so the pages stay balanced.

**R26 Boundaries.** Go through the brief's Avoid list item by item: the text, the
headings and the image descriptions respect each one, including what a picture could
add without the text saying it (a snake in the grass of a book that avoids snakes).
The verdict names each item. The same list goes into the relevant scene specs' Must
not show, the translation's bilingual review and the image review.

**R24 Cast.** Everyone who appears or speaks is in the brief's Cast, and everyone in
the Cast appears or the verdict says why not. Adding or removing a person (a parent
who was "maybe" in the brief) is a change to the brief first, then to the text.

## The review file

`checks/manuscript-vNN.review.json` holds the verdicts for the judged rules of one
manuscript version:

```json
{
  "manuscript": "manuscript/v02.md",
  "verdicts": {
    "R01": {"pass": true, "note": "adventure hike on the real trail, calm ending, as in brief/v02.md"},
    "R07": {"pass": false, "note": "S03: Dad reads the sign; let Lev choose"}
  }
}
```

`manuscript` is required and must be the checked text. A verdict needs `pass` (true
or false) and a `note` that quotes or names the scene; a verdict without a note, a
bare `true`, or an unknown rule ID is listed under `review_problems` and the rule
stays `unscored`. A judged rule without a verdict is `unscored` and counts as failed
when it is a `must`.

### Owner overrides

When the owner decides to keep a measured result the rules would fail (usually the
length), record it in the same file instead of rewriting:

```json
"overrides": {
  "R25": {"by": "owner", "note": "keeps the 11-minute text: it is the family's long Friday read"}
}
```

Only `auto` rules can be overridden; the judged rules are the agent's own verdicts.
An overridden rule has the status `override`, does not count as failed, and is
listed in `score.overridden`; the approval copies the list into
`manuscript_approval.overrides`, and the audit names it in a warning.

`story_check.py report --write` replaces `checks/manuscript-vNN.json` and `.md` when
the manuscript bytes are unchanged (only the verdicts or overrides changed); for a
changed text it refuses and asks for a new manuscript version. The report's
`sha256` is the hash of the file; `text_sha256` is the hash of the read-aloud
words that the approval records.
