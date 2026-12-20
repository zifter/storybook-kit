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
- **Real places:** Aphrodite nature trail, Akamas peninsula, Cyprus
- **Real people:** Lev (the reader, first name only) and Dad
- **Companions:** Glim, a pocket-sized creature with a glowing tail
- **Franchise requests:** the owner asked for a Pokémon; Glim is an original creature in that spirit, and the owner agreed
- **Tone:** brave, warm, a little funny
- **Avoid:** getting lost for long, snakes, injuries
- **Names:** Lev (ru: Лёва); Glim (ru: Глим); Dad (ru: папа)
- **Style reference:** the owner will send a reference image; ask before choosing a style
- **Retelling source:** none

## Open questions

- none

## Asked and answered

- Sleepy story or adventure? An adventure hike, ending calm for bedtime.
```

| Field | Required | Contents |
| --- | --- | --- |
| `Status` | yes | `draft` while questions are open; `confirmed <YYYY-MM-DD>` once the owner agreed. Only a confirmed brief passes the check. |
| Reader | yes | Who the story is for: first name and age (an age number is required). |
| Occasion | yes | Reading situation: bedtime read-aloud, a gift, reading alone, a trip. |
| Read-aloud time | yes | Minutes, `N` or `N-M`. The check turns it into a word range per language. |
| Languages | yes | BCP 47 tags, primary first, separated by commas: `en, ru`. Comments go in parentheses. Several languages are one book with translations. |
| Genre | yes | The kind of story: adventure, fairy tale, everyday, bedtime... Map it to the closed [catalog genre](../../story-workflow/references/catalog.md) in `project.json`. |
| Setting | yes | Realistic or fantasy; time and place in a sentence. |
| Plot type | yes | Adventure or journey, quest, everyday, lullaby, mystery... with progress beats when it is a journey. |
| Real places | yes | Named real places, or `none`. A real place needs [setting research](../../story-research/SKILL.md). |
| Real people | yes | Who appears, as the owner wants them named (first names, roles), or `none`. Nothing private. |
| Companions | yes | Pets, toys, creatures, friends; `none` if the hero is alone. |
| Franchise requests | yes | A named copyrighted character or creature and the original creature that replaces it, or `none`. |
| Tone | yes | Funny, cosy, brave, quiet... |
| Avoid | yes | Fears, topics or words to avoid, or `none`. |
| Names | yes | Canonical names separated by `;`, each with its form per translation in parentheses: `Lev (ru: Лёва)`. Used by the name and translation checks. `none` if nobody is named. |
| Style reference | yes | The owner's reference image or style, or "propose options and ask". Never "agent's choice" unless the owner said so. |
| Retelling source | no | For a retelling: the public-domain source (author, title, year or "folk tale"). |
| Notes | no | Anything else the owner said that matters. |

`## Open questions` lists what is still unknown, one bullet each; `- none` when all
are answered. `## Asked and answered` keeps the questions and the owner's answers,
so a retrospective can see what was confirmed.
