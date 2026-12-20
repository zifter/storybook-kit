# Story pipeline fixture

A synthetic library for the story pipeline tests (`tests/test_story.py`). It is
invented: no real people and no personal data; "Lev" and "Dad" are made-up
characters. The Fig Pool trail on Cape Lumen is an invented place, so no agent copies
a fixture's facts into a book about a real trail.

`library/glim-trail` is one book in English with a Russian translation. It seeds
six lessons from earlier books:

1. `brief/v01.md` is a draft with open questions about the plot type ("sleepy
   story or adventure?"); `manuscript/v01.md` is the lullaby that came out of it.
   `brief/v02.md` confirms an adventure hike with a calm bedtime landing.
2. `manuscript/v01.md` uses a generic pine forest; `references/setting-v01.md`
   researches the real trail and `manuscript/v02.md` uses it.
3. The style is not chosen: the brief's Style reference says to ask the owner.
4. Nothing is illustrated; the text is checked and then approved first.
5. English and Russian are one book (`translations`), not two books.
6. The owner asked for a Pokémon; Glim is an original creature in that spirit.

7. `brief/v01.md` has "maybe Mum" in the Cast and an open Likeness; `brief/v02.md`
   lists the full cast and says the characters are generic.

`manuscript/v01.md` also has a long sentence, a scene without an image description
and a misspelled name (`Leva`), so the report fails on them. `checks/` holds the
agent's verdicts for the judged rules of `manuscript/v02.md`.
