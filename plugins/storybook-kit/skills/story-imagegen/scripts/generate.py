#!/usr/bin/env python3
"""Run the ready jobs of a render plan through an image backend and record each attempt.

Backends:
  codex-cli  the Codex CLI's built-in image generation (`codex exec`), for hosts
             without their own image tool, such as Claude Code
  openai     the OpenAI Images API (needs OPENAI_API_KEY)
  command    any local command; the template gets {prompt}, {output} and {inputs}

The script never retries an attempt on its own: `reuse` jobs are skipped, and
`retry_needed` jobs run only with --retry. A `reconcile` job (a call whose outcome is
unknown) never runs here: resolve it first with record_attempt.py --image (it arrived)
or --reconciled "<what was checked>" (it did not), so a lost submission is not paid twice.

The backend's effective settings (model, size, quality, command) are resolved before
planning and recorded in each receipt as `effective`. A matching result made by
another backend or with other effective settings is reported as `other_backend`:
select that result, or pass --rerun-other-backend to make a new one with this backend.
The output may be PNG, JPEG or WebP; the stored file gets the suffix of its real format.

--session (or $STORYBOOK_SESSION) records the agent session that runs the generator as
`generator_session` in every receipt. The fresh-eyes review must come from another
session (story-review), and the audit compares the two.
"""

import sys

# Python version guard: stop with a clear message instead of a traceback.
if sys.version_info < (3, 11):
    sys.exit(
        f"{__file__.replace(chr(92), '/').rsplit('/', 1)[-1]}: Storybook Kit needs Python 3.11 or newer; "
        f"this is Python {sys.version.split()[0]} ({sys.executable}). Run it with a newer python3, "
        "for example /opt/homebrew/bin/python3 or 'uv run --python 3.11 python <script>'."
    )

import argparse
import base64
import concurrent.futures
import json
import os
import shlex
import subprocess
import tempfile
import urllib.request
import uuid
from pathlib import Path

from attempts import effective_settings, finish, job_key, open_receipt, plan, project_path, session_id, write


def codex_cli(root, job, prompt, inputs, output, timeout):
    message = (
        "Use your built-in image generation tool to create exactly ONE image that follows "
        f"the brief below, then copy the generated image file to: {output}\n"
        "Do not draw it with code and do not edit any other file. "
        "The attached images are the references the brief lists, in the same order. "
        "Reply only with the saved path.\n\n" + prompt
    )
    command = ["codex", "exec", "--skip-git-repo-check", "--sandbox", "workspace-write"]
    command += ["-C", str(output.parent)]
    if model := job["settings"].get("model"):
        command += ["-m", model]
    for path in inputs:
        command += ["-i", str(path)]
    command += ["--", message]
    # Codex reads stdin when it is not a terminal: close it, or the call hangs.
    done = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if done.returncode != 0 and not output.is_file():
        raise RuntimeError(done.stderr[-2000:] or done.stdout[-2000:])


def multipart(fields, files):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for name, value in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
    for name, path in files:
        body += (
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; '
            f'filename="{path.name}"\r\nContent-Type: image/{path.suffix.lstrip(".").replace("jpg", "jpeg")}\r\n\r\n'
        ).encode()
        body += path.read_bytes() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def openai_api(root, job, prompt, inputs, output, timeout):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    # The same resolved values that the receipt records as `effective`.
    resolved = effective_settings("openai", job)
    fields = {
        "model": resolved["model"],
        "prompt": prompt,
        "size": resolved["size"],
        "quality": resolved["quality"],
        "n": "1",
    }
    headers = {"Authorization": f"Bearer {key}"}
    if inputs:
        body, kind = multipart(fields, [("image[]", path) for path in inputs])
        url = "https://api.openai.com/v1/images/edits"
    else:
        body, kind = json.dumps(fields | {"n": 1}).encode(), "application/json"
        url = "https://api.openai.com/v1/images/generations"
    request = urllib.request.Request(
        url, data=body, headers=headers | {"Content-Type": kind}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        request_id = response.headers.get("x-request-id")
        data = json.loads(response.read())
    output.write_bytes(base64.b64decode(data["data"][0]["b64_json"]))
    return request_id


def command_backend(template):
    def run(root, job, prompt, inputs, output, timeout):
        prompt_file = output.with_suffix(".prompt.md")
        prompt_file.write_text(prompt, encoding="utf-8")
        args = []
        for token in shlex.split(template):
            if token == "{inputs}":
                args += [str(path) for path in inputs]
            else:
                args.append(token.format(prompt=prompt_file, output=output, inputs=""))
        done = subprocess.run(
            args,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if done.returncode != 0:
            raise RuntimeError(done.stderr[-2000:] or f"exit {done.returncode}")

    return run


def run_job(root, job, backend_name, backend, timeout, effective, session=None):
    path, receipt = open_receipt(root, job, backend_name, effective, session)
    prompt = project_path(root, job["prompt"]).read_text(encoding="utf-8")
    inputs = [project_path(root, entry["path"]) for entry in job["inputs"]]
    receipt["status"] = "requested"
    receipt["requested_at"] = receipt["created_at"]
    write(path, receipt)
    with tempfile.TemporaryDirectory(prefix="storybook-render-") as folder:
        output = Path(folder).resolve() / "output.png"
        try:
            request_id = backend(root, job, prompt, inputs, output, timeout)
        except subprocess.TimeoutExpired as error:
            image = output if output.is_file() else None
            return path, finish(root, path, receipt, image, f"timeout: {error}")
        except Exception as error:  # noqa: BLE001 - any backend failure is recorded
            return path, finish(root, path, receipt, None, error)
        return path, finish(
            root, path, receipt, output, "no image was produced", request_id
        )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("project", type=Path)
    parser.add_argument("--plan", default="renders/plan.json")
    parser.add_argument(
        "--backend", choices=["codex-cli", "openai", "command"], required=True
    )
    parser.add_argument("--command", help="command template for --backend command")
    parser.add_argument(
        "--limit", type=int, required=True, help="maximum number of new generations"
    )
    parser.add_argument("--jobs", type=int, default=4, help="parallel generations")
    parser.add_argument(
        "--timeout", type=int, default=900, help="seconds per generation"
    )
    parser.add_argument("--only", nargs="*", help="job IDs to run")
    parser.add_argument(
        "--retry", action="store_true",
        help="also run retry_needed jobs (reconcile jobs never run: resolve them with record_attempt.py)"
    )
    parser.add_argument(
        "--rerun-other-backend", action="store_true",
        help="also run other_backend jobs: a matching result exists, made by another backend or settings"
    )
    parser.add_argument(
        "--session",
        help="the agent session that generates (default: $STORYBOOK_SESSION); recorded as generator_session",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.project.resolve()
    if args.backend == "command" and not args.command:
        parser.error("--backend command needs --command")
    backend = {
        "codex-cli": codex_cli,
        "openai": openai_api,
        "command": command_backend(args.command or ""),
    }[args.backend]
    def effective(job):
        return effective_settings(args.backend, job, args.command)

    try:
        report = plan(root, args.plan, effective)
        jobs = {
            job_key(job): job
            for job in json.loads(project_path(root, args.plan).read_text())["jobs"]
        }
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not read the render plan: {error}\n")
    runnable = (
        {"ready"}
        | ({"retry_needed"} if args.retry else set())
        | ({"other_backend"} if args.rerun_other_backend else set())
    )
    selected = [
        entry
        for entry in report["jobs"]
        if entry["status"] in runnable and (not args.only or entry["id"] in args.only)
    ]
    def label(entry):
        return entry["id"] + (f" ({entry['candidate']})" if entry.get("candidate") is not None else "")

    def skip(entry):
        item = {"id": entry["id"], "status": entry["status"]}
        if entry.get("candidate") is not None:
            item["candidate"] = entry["candidate"]
        if entry["status"] == "other_backend":
            item.update(made_by=entry["made_by"], result=entry["result"]["path"], receipt=entry["receipt"])
        return item

    skipped = [
        skip(entry)
        for entry in report["jobs"]
        if entry not in selected and (not args.only or entry["id"] in args.only)
    ]
    over_limit = [label(entry) for entry in selected[args.limit :]]
    selected = selected[: max(args.limit, 0)]
    if args.dry_run:
        print(
            json.dumps(
                {
                    "would_run": [label(e) for e in selected],
                    "effective": {label(e): e["effective"] for e in selected},
                    "over_limit": over_limit,
                    "skipped": skipped,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(args.jobs, 1)) as pool:
        futures = {
            pool.submit(
                run_job,
                root,
                jobs[(entry["id"], entry.get("candidate"))],
                args.backend,
                backend,
                args.timeout,
                entry["effective"],
                session_id(args.session),
            ): entry
            for entry in selected
        }
        for future in concurrent.futures.as_completed(futures):
            try:
                path, receipt = future.result()
            except Exception as error:  # noqa: BLE001 - report the rest of the batch
                results.append({"id": futures[future]["id"], "receipt": None, "status": "error",
                                "image": None, "error": str(error)[-2000:]})
                continue
            results.append(
                {
                    "id": path.parent.parent.name,
                    "receipt": path.relative_to(root).as_posix(),
                    "status": receipt["status"],
                    "image": receipt.get("result", {}).get("path"),
                    "error": receipt.get("error"),
                    **({"unverified_output": receipt["unverified_output"]}
                       if receipt.get("unverified_output") else {}),
                }
            )
    results.sort(key=lambda item: (item["id"], item["receipt"] or ""))
    print(
        json.dumps(
            {"results": results, "over_limit": over_limit, "skipped": skipped},
            indent=2,
            ensure_ascii=False,
        )
    )
    if any(item["status"] != "succeeded" for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
