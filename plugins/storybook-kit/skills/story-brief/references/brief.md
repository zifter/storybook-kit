# Brief format

`brief/vNN.md`, written in the owner's language or English. Field names stay in
English so `story_check.py brief` can read them; values are free text. Each field is
one line `- **Field:** value`. `none` is a valid answer; `?`, `TBD`, `ask`, `unknown`
or an empty value means the question is still open.

```markdown
# Brief v02

Status: confirmed 2026-12-20

- **Reader:** Lev, 6
- **Occasion:** bedtime read-aloud by a parent
- **Read-aloud time:** 2-3 minutes
- **Languages:** en, ru (one book with a language switch; en is primary)
- **Genre:** adventure
- **Setting:** realistic, a real trail, with one invented creature
- **Plot type:** adventure hike with progress beats, calm landing for bedtime
- **Real places:** Fig Pool trail, Cape Lumen, starting at the fig tree pool (an invented example place)
- **Real people:** Lev (the reader, first name only) and Dad
- **Cast:** Lev (6, the hero); Dad; Glim (the creature). Mum is not in this story.
- **Likeness:** from photos: Lev, Dad; photos: the owner keeps them in their own photo folder, never in the repository; consent: Lev's parents (the owner) agree to a recognisable likeness; backends: codex-cli only; Dad is about twice Lev's height
- **Companions:** Glim, a pocket-sized creature with a glowing tail
- **Franchise requests:** the owner asked for a Pokémon; Glim is an original creature in that spirit, and the owner agreed
- **Tone:** brave, warm, a little funny
- **Avoid:** getting lost for long, snakes, injuries
- **Names:** Lev (ru: Лёва); Glim (ru: Глим); Dad (ru: папа)
- **Style reference:** the owner will send a reference image; ask before choosing a style
- **Read-aloud pace:** en 120 (the owner timed a book they read every night)
- **Conditions:** journey, bedtime, real-place, franchise
- **Text:** new
- **Profile:** narrative
- **Retelling source:** none

## Open questions

- none

## Asked and answered

- Sleepy story or adventure? An adventure hike, ending calm for bedtime.
- Is Mum in it, and should Lev and Dad look like the family? No Mum this time; yes,
  from photos the owner sends before the art book.
```

| Field | Required | Contents |
| --- | --- | --- |
| `Status` | yes | `draft` while questions are open; `confirmed <YYYY-MM-DD>` once the owner agreed. Only a confirmed brief passes the check. |
| Reader | yes | Who the story is for: first name and age (an age number is required). With several children, the youngest age sets the sentence limits. |
| Occasion | yes | Reading situation: bedtime read-aloud, a gift, reading alone, a trip. |
| Read-aloud time | yes | Minutes, `N` or `N-M` (`5-10 min`, `5-10 минут`). Ask whether it is a range, a ceiling or about that long: `up to 3 minutes` (`до 3 минут`) is a ceiling (half to all of it is fine, nothing over it), `2-3 minutes` a range and `3 minutes` an approximate time (each with the 20% margin of R02). The check turns it into a word range per language. |
| Languages | yes | BCP 47 tags, primary first, separated by commas: `en, ru`. Comments go in parentheses. Several languages are one book with translations. |
| Genre | yes | The kind of story: adventure, fairy tale, everyday, bedtime... Map it to the closed [catalog genre](../../story-workflow/references/catalog.md) in `project.json`. |
| Setting | yes | Realistic or fantasy; time and place in a sentence. |
| Plot type | yes | Adventure or journey, quest, everyday, lullaby, mystery... with progress beats when it is a journey. |
| Real places | yes | Named real places with the district and start point, or `none` (a comment may follow: `none (invented trail)`). A real place needs [setting research](../../story-research/SKILL.md). |
| Real people | yes | Who appears, as the owner wants them named (first names, roles), or `none`. Nothing private. |
| Cast | yes | Everyone who appears in the story: people, companions, creatures, each with a role. Nobody else appears; "maybe" is not an answer. Story rule R24 checks the text against it. |
| Likeness | yes | `generic` (invented looks, or an agreed fictional design), or `from photos: <who>; photos: <where the owner keeps them>; consent: <who may allow it and agreed>; backends: <generators that may receive the photos>` with relative heights if known. Ask separately whether the person should be recognisable or only inspire the design, who may allow each photo (for a child, a parent or guardian), and which generators may receive it. The photos stay outside the book folder, every repository and every reader edition. Everyone named here is in the Cast. |
| Conditions | no | The [story-rule conditions](../../story-write/references/story-rules.md) the owner confirmed: any of `journey`, `bedtime`, `real-place`, `franchise`, `retelling`, or `none`. Replaces the keyword inference, which only reads English and Russian. |
| Text | no | `new` (default), `supplied` or `adapted`. **Supplied:** the owner's text, kept word for word. Occasion, Read-aloud time, Genre, Setting, Plot type, Companions, Franchise requests and Tone may be left out (they describe a story that already exists); research, concepts and an outline are not required; the report scores the story-craft rules as advice and keeps safety, originality, sources, scene headings, names, facts, cast and Avoid as gates. **Adapted:** the agent adapts the owner's text: every field is needed and every rule is a gate, but there are no concepts to choose and the outline is checked only when there is one. **New:** the whole pipeline. |
| Profile | no | What kind of book it is, which decides which story-craft rules are gates: `narrative` (default: a child hero with a goal, an obstacle and choices), `lyrical` (a lullaby, poem or song), `explanatory` (nonfiction) or `memoir` (a true family memory). Ask before pitching which constraint may move; the [rule profiles](../../story-write/references/story-rules.md#profiles) list the rules that become advice. |
| Deferred languages | no | Translation languages the owner agreed to add later; the approval gates skip them until they are removed from this field. |
| Companions | yes | Pets, toys, creatures, friends; `none` if the hero is alone. |
| Franchise requests | yes | A named copyrighted character or creature and the original creature that replaces it, or `none`. |
| Tone | yes | Funny, cosy, brave, quiet... |
| Avoid | yes | Fears, topics or words to avoid, or `none`. |
| Names | yes | Canonical names separated by `;`, each with its form per translation in parentheses: `Lev (ru: Лёва)`. Every named character, including creatures invented while planning. Used by the name and translation checks. `none` if nobody is named. |
| Style reference | yes | The owner's reference image or style, or "propose options and ask". Never "agent's choice" unless the owner said so (then write the owner's words). |
| Read-aloud pace | no | Words per minute measured with the owner (`110`, or per language `ru 105, en 130`); replaces the [default pace](../../story-write/references/story-rules.md#how-each-rule-is-measured) for the word ranges. |
| Retelling source | no | For a retelling: the public-domain source (author, title, edition or year, or "folk tale"). Required when the plot type or genre is a retelling; stop and ask when it is uncertain. |
| Notes | no | Anything else the owner said that matters. |

`## Open questions` lists what is still unknown, one bullet each; `- none` when all
are answered. `## Asked and answered` keeps the questions and the owner's answers,
so a retrospective can see what was confirmed.
