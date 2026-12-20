# Generating images from Codex

Codex has a built-in image generation tool (`image_generation` in
`codex features list`). Use it directly for studies, a representative scene and
single redraws; use `generate.py --backend codex-cli` for a series.

## One image in this session

1. `python3 <skill-dir>/scripts/record_attempt.py <book> <job> --begin --backend codex-imagegen`
   opens the receipt (say `v03`) and prints the prompt file and the reference images in
   the order the prompt lists them.
2. Open every reference image with the image viewer so it is in the
   conversation, then call the image tool with the prompt text unchanged.
3. Codex saves the result under `$CODEX_HOME/generated_images/<session>/`
   (`~/.codex/generated_images/...`). Record it:
   `python3 <skill-dir>/scripts/record_attempt.py <book> <job> --receipt v03 --image <that file>`
   (add `--not-sent <input-id>` for a reference that could not be attached).

## A series

Each `codex exec` call is a separate, short Codex session with only the prompt
and the references, which keeps the main session's context small and lets four
images render in parallel:

```sh
python3 <skill-dir>/scripts/generate.py <book> --backend codex-cli --limit 12 --jobs 4
```

The sandbox must allow running `codex` itself and network access for it. If a
nested call is refused, fall back to one image at a time in this session.

## Notes

- Results are 1536×1024 (landscape) or 1024×1536 PNG files of about 3 MB.
- Ask for one image per call. Requests for "a sheet of variants" mix styles.
- A soft vignette or white border in the prompt is often ignored; do not rely on
  the generator for layout margins.

## Session and review

Pass `--session <this session's ID>` (or set `STORYBOOK_SESSION`) on every
`record_attempt.py` and `generate.py` call, so each receipt names the generating
session. The [fresh-eyes review](../../story-review/SKILL.md#fresh-eyes-review) of the
images runs in a new Codex session (or another agent) that gets only the image, the
spec's Anchor and `Emotion:` lines, the expression sheet and `checks.json`, never the
prompt, and writes the record with its own `--session`.
