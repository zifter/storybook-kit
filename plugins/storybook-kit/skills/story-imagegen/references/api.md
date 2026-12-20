# API and custom tools

## OpenAI Images API

`generate.py --backend openai` needs `OPENAI_API_KEY`. Without reference inputs it
calls `/v1/images/generations`; with inputs it sends them, in plan order, to
`/v1/images/edits`. Job settings:

| Setting | Default |
| --- | --- |
| `model` | `gpt-image-1` |
| `size` | from `aspect`: landscape `1536x1024`, portrait `1024x1536`, square `1024x1024` |
| `quality` | `high` |

The response's `x-request-id` is stored in the receipt as `request_id`. These
resolved values are the job's `effective` settings: the dry run shows them and every
receipt records them, so a result made with another model, size or quality is
reported as `other_backend` instead of reused.

## Any other generator

`--backend command` runs a local program per job:

```sh
python3 <skill-dir>/scripts/generate.py <book> --backend command --limit 4 \
  --command 'my-image-tool --prompt-file {prompt} --out {output} {inputs}'
```

`{prompt}` is a file with the composed prompt, `{output}` is where the program
must write one PNG, JPEG or WebP image (whatever the file name says: the format is
read from the bytes), and `{inputs}` expands to the reference image paths in plan
order. A non-zero exit, a missing output or an output that is not a complete image
marks the attempt failed; the command template is part of the `effective` settings.

Record the generator's real name and model in the job's `generator` and
`settings` (via `compose_prompt.py --generator ... --settings '{...}'`): they are
part of the fingerprint, so switching generators never silently reuses an old
result.
