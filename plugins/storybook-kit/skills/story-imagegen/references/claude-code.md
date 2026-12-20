# Generating images from Claude Code

Claude Code has no image generator of its own. Choose the first backend that
works on this machine, and say which one you used.

## 1. Codex CLI (preferred when installed)

Check once per session:

```sh
codex --version
codex features list | grep image_generation    # must say: stable  true
codex login status
```

Then run the plan:

```sh
python3 <skill-dir>/scripts/generate.py <book> --backend codex-cli --limit <n> --jobs 4 --dry-run
python3 <skill-dir>/scripts/generate.py <book> --backend codex-cli --limit <n> --jobs 4
```

Run the real batch with Bash `run_in_background` and wait for the completion
notice: four images take about five to ten minutes. Do not start a second copy of
the same batch while one runs; check `renders/<job>/attempts/` first.

Calling `codex exec` by hand instead of the script: close stdin
(`< /dev/null`). With an open pipe, Codex waits for stdin and the call hangs
without ever starting a session. Pass references with `-i <file>` and give an
absolute output path in the message.

## 2. OpenAI Images API

With `OPENAI_API_KEY` in the environment:
`python3 <skill-dir>/scripts/generate.py <book> --backend openai --limit <n>`. Settings in the
job (`model`, `size`, `quality`) are passed through; reference images go to the
edits endpoint. See [API and custom tools](api.md).

## 3. An image MCP server

If the session has an image-generation MCP tool (for example a Higgsfield or a
Canva connector) and the user agreed to use it, open the receipt with
`record_attempt.py --begin --backend <tool>`, call the tool with the prompt it prints,
attach the listed references if the tool accepts them, and finish the same receipt with
`record_attempt.py --receipt vNN --image <file>`. If the tool cannot take reference
images, say so and record them with `--not-sent <input-id> ...`: characters will
drift, the result needs a closer review, and it is not reused as a complete render.

## Looking at results

Do not open dozens of full PNG files one by one. Build a sheet first:
`python3 <skill-dir>/../story-review/scripts/contact_sheet.py <book> --candidates --output <scratch>/sheet.jpg`,
read it, then open full-size crops only where a check needs detail (a small prop,
eyes in the bushes, what a window shows).

## Session and review

Set `STORYBOOK_SESSION` to this conversation's session ID (or pass `--session`) before
`generate.py` or `record_attempt.py`, so every receipt names the generating session.
The [fresh-eyes review](../../story-review/SKILL.md#fresh-eyes-review) of those images
runs in a subagent (or another Claude Code or Codex session) that gets only the image,
the spec's Anchor and `Emotion:` lines, the expression sheet and `checks.json`, never
the prompt, and writes the record with its own `--session`.
