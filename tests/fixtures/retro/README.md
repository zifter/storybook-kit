# Retrospective fixture

A synthetic library for `story-retro` tests. It is invented: no real people, no
personal data. It reproduces five process failures from earlier book attempts:

1. The brief was read as a lullaby/song; the owner wanted a hiking adventure
   (intake did not confirm genre and plot type).
2. The story was set in a generic pine forest; the owner meant a real trail,
   the Gull Rock Trail on Cape Lumen, a place invented for this fixture (no
   real-location reference step).
3. A pencil style was chosen without asking and was replaced by the owner's
   reference image (no style-intake step).
4. Images were generated before the owner saw the text (no text approval gate).
5. The Russian edition was made as a second book, `trail-hike-ru`, instead of a
   translation of `trail-hike` (no single-book translation check).

`owner-notes.md` is the free-form feedback passed with `--notes`. The expected
retrospective is the worked example in
`plugins/storybook-kit/skills/story-retro/references/example/`.
