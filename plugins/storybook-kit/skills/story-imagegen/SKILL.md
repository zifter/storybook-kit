---
name: story-imagegen
description: Generate story images (studies, character references, scene illustrations) with whatever image generator the current agent can reach, and record every call. Use whenever a Storybook Kit stage needs an actual image, including from Claude Code or another agent without a built-in image tool.
---

# Generate images

This stage turns planned jobs into images. It does not decide what to draw: the
[render stage](../story-render/SKILL.md) composes each prompt and job, and the
[review stage](../story-review/SKILL.md) accepts or rejects the result.

Every image waits for the [manuscript approval gate](../story-approve/SKILL.md#3-the-gate):
before the first call for a book, run
`python3 <skill-dir>/../story-approve/scripts/approval.py check <book>` (every requested language) and stop
on a non-zero exit. Before the first scene image, also run `approval.py check <book> --cast`:
the owner approves the turnaround sheets and the height line-up before any scene is
drawn. The style follows the owner's choice from the art book, never a default. The
scripts need Python 3.11 or newer (`python3 --version`).

## 1. Pick the backend for this agent

Scripts are named relative to `<skill-dir>`, the folder that holds this SKILL.md (for example the plugin cache of the host). Run them with that path from the workspace that holds the book, with Python 3.11 or newer: the book path stays relative to your working directory.

Read the guide for the agent you are running in before the first call:

| Agent | Default backend | Guide |
| --- | --- | --- |
| Codex (CLI, app, IDE) | its built-in image tool; `generate.py --backend codex-cli` for batches | [Codex](references/codex.md) |
| Claude Code, Claude desktop | `generate.py --backend codex-cli` when the Codex CLI is installed, otherwise `--backend openai` or an image MCP server | [Claude Code](references/claude-code.md) |
| Any other agent, CI, a script | `--backend openai` or `--backend command` | [API and custom tools](references/api.md) |

If no backend is available, stop at the composed prompts, mark the scenes
`awaiting render` in `review.md`, and say which backend would unblock them.

## 2. Check before spending

- Run `compose_prompt.py` for the scenes (see the render stage). It writes the
  prompt, `checks.json` and the job in `renders/plan.json`.
- Run `generate.py <book> --backend <name> --limit <n> --dry-run`. It lists the
  jobs it would run, the jobs over the limit and the jobs it skips (`reuse`,
  `missing_input`, `reconcile`, `retry_needed`).
- Take `--limit` from the agreed budget in `story.md` minus what the receipts
  under `renders/` already spent, and never more than the batch you will review
  next; name that batch with `--only`. Never raise it without the user's agreement.
- A `reconcile` job is a call whose outcome is unknown (`requested` or `unknown`). It
  never runs again, not even with `--retry`: check the provider (a job list, a
  download folder) and record the result with `record_attempt.py <book> <job>
  --image <file>` if it arrived, or `--reconciled "<what you checked>"` if it did not;
  only then can `--retry` run it.

## 3. Generate in small batches

1. One representative scene first, when the style or cast is new. Look at it at
   full size before starting the series.
2. Then the series in batches of about four parallel jobs (`--jobs 4`). Expect
   two to five minutes per image from Codex or the Images API. Run long batches
   in the background and wait for the completion notice instead of polling.
3. After every batch, build a review sheet and look at it before the next batch:
   `python3 <skill-dir>/../story-review/scripts/contact_sheet.py <book> --candidates --output <sheet>.jpg`.
   A batch with a shared defect (wrong background, wrong time of day) is fixed
   in the world register or the spec, recomposed, and only then regenerated.

## 4. Record every call

`generate.py` writes one receipt per call in `renders/<job>/attempts/vNN.json`,
moving it through `planned`, `requested`, then `succeeded` or `failed`, and
stores the image through `store_image.py` (`assets/images/<sha256>.png`).

When an image comes from a tool the script does not drive (the agent's own image
tool, an MCP server, a file the user supplied):

```sh
python3 <skill-dir>/scripts/record_attempt.py <book> s05 --show                  # prompt and inputs to attach, in order
python3 <skill-dir>/scripts/record_attempt.py <book> s05 --image <file> --backend <tool-name>
python3 <skill-dir>/scripts/record_attempt.py <book> s05 --failed "<reason>"      # refusals and errors count too
```

Never retry a call whose outcome is unknown before checking whether it produced
an image. A refused or failed call is recorded, not hidden.
