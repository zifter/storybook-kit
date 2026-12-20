---
name: story-imagegen
description: Generate story images (studies, character references, scene illustrations) with whatever image generator the current agent can reach, and record every call. Use whenever a Storybook Kit stage needs an actual image, including from Claude Code or another agent without a built-in image tool.
---

# Generate images

## At a glance

- **Needs:** a render plan with `ready` jobs and an agreed budget.
- **Stop when:**
  - a job is `reconcile` (an unknown outcome): resolve it first.
  - a job is `other_backend`: select the existing result or rerun it on purpose.
  - the next batch would exceed the agreed limit.
- **Leaves:** one receipt per call in `renders/<job>/attempts/` and stored images.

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

Name your agent session on every call: `--session <id>` on `generate.py` and
`record_attempt.py` (or `export STORYBOOK_SESSION=<id>` once), with your host's
session or conversation ID or any string that stays the same for this session. Each
receipt records it as `generator_session`. You never review your own images: the
[fresh-eyes review](../story-review/SKILL.md#fresh-eyes-review) runs in another
session, and the release audit fails a review from the generating session or for an
image whose generator session is unknown.

## 2. Check before spending

- Run `compose_prompt.py` for the scenes (see the render stage). It writes the
  prompt, `checks.json` and the job in `renders/plan.json`.
- Run `generate.py <book> --backend <name> --limit <n> --dry-run`. It lists the
  jobs it would run with their `effective` settings (the backend's resolved model,
  size and quality), the jobs over the limit and the jobs it skips (`reuse`,
  `missing_input`, `reconcile`, `retry_needed`, `other_backend`).
- An `other_backend` job already has a result for the same inputs, made by another
  backend or other effective settings. Show it to the owner and select it, or make a
  new image with this backend on purpose (`--rerun-other-backend`); never let a
  backend switch reuse or redo work silently.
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
   The sheet is for gross defects: faces and hands are judged at full size in the
   fresh-eyes review, never on the sheet.

## 4. Record every call

`generate.py` writes one receipt per call in `renders/<job>/attempts/vNN.json`,
moving it through `planned`, `requested`, then `succeeded` or `failed`, with the
`effective` settings, and stores the image through `store_image.py`
(`assets/images/<sha256>.<png|jpg|webp>`: the suffix of the image's real format, so a
backend may return PNG, JPEG or WebP). An output that is not a complete image
resolves its receipt as `failed`, keeps the bytes as `vNN.output` beside it, and the
rest of the batch still runs and is reported.

When an image comes from a tool the script does not drive (the agent's own image
tool, an MCP server, a file the user supplied), open the receipt **before** the call
and finish the same receipt after it:

```sh
python3 <skill-dir>/scripts/record_attempt.py <book> s05 --begin --backend <tool-name>  # receipt v03, prompt and inputs in order
python3 <skill-dir>/scripts/record_attempt.py <book> s05 --receipt v03 --image <file>
python3 <skill-dir>/scripts/record_attempt.py <book> s05 --receipt v03 --image <file> --not-sent wolf/default
python3 <skill-dir>/scripts/record_attempt.py <book> s05 --receipt v03 --failed "<reason>"   # refusals and errors count too
```

`--begin` refuses while the job has an unresolved call, and records the inputs as they
were when the call started; `--not-sent` names every planned reference the tool could
not attach, so the result is kept but never reused as a complete render. A session
that crashed between begin and finish resolves the receipt with `--receipt v03
--image` (it arrived) or `--reconciled "<what you checked>"` (it did not). Never retry
a call whose outcome is unknown before checking whether it produced an image. A
refused or failed call is recorded, not hidden.
