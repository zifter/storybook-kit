#!/usr/bin/env python3
"""Compare render jobs with local attempt records without calling a generator.

With --backend the plan also compares the generator that would run (its effective
model, size and quality) with the one that made a matching result: a result from
another backend is reported as `other_backend`, never silently reused or redone."""

import sys

# Python version guard: stop with a clear message instead of a traceback.
if sys.version_info < (3, 11):
    sys.exit(
        f"{__file__.replace(chr(92), '/').rsplit('/', 1)[-1]}: Storybook Kit needs Python 3.11 or newer; "
        f"this is Python {sys.version.split()[0]} ({sys.executable}). Run it with a newer python3, "
        "for example /opt/homebrew/bin/python3 or 'uv run --python 3.11 python <script>'."
    )

import argparse
import hashlib
import json
import re
from pathlib import Path

from style_status import project_path, read_object

ASSET_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*", re.IGNORECASE)
BACKENDS = ("codex-cli", "openai", "command")
SIZES = {"landscape": "1536x1024", "portrait": "1024x1536", "square": "1024x1024"}
OPENAI_MODEL = "gpt-image-1"


def effective_settings(backend, job, command=None):
    """What actually reaches the generator for a job: the backend and its resolved
    model, size and quality, after the backend's defaults are applied."""
    settings = job.get("settings") or {}
    if backend == "openai":
        aspect = str(settings.get("aspect", "landscape")).split()[0]
        return {
            "backend": "openai",
            "model": settings.get("model", OPENAI_MODEL),
            "size": settings.get("size", SIZES.get(aspect, SIZES["landscape"])),
            "quality": settings.get("quality", "high"),
            "inputs": "edits" if job.get("inputs") else "none",
        }
    if backend == "codex-cli":
        return {"backend": "codex-cli", "model": settings.get("model") or "codex default"}
    if backend == "command":
        return {"backend": "command", "command": command or ""}
    return {"backend": backend}


def same_backend(receipt, effective):
    """Did this receipt come from the same backend with the same effective settings?"""
    if "effective" in receipt:
        return receipt["effective"] == effective
    # A receipt from before 0.11.0 names only its backend.
    return receipt.get("backend") == effective["backend"]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def snapshot(root, job):
    inputs = []
    ids = set()
    for entry in job["inputs"]:
        key = (entry["role"], entry["id"])
        if key in ids:
            raise ValueError(f"{job['id']}: duplicate input role/ID {key}")
        ids.add(key)
        inputs.append({**entry, "sha256": digest(project_path(root, entry["path"]))})
    prompt = digest(project_path(root, job["prompt"]))
    payload = {
        "generator": job["generator"],
        "settings": job.get("settings", {}),
        "prompt_sha256": prompt,
        "inputs": [
            {key: entry[key] for key in ("role", "id", "sha256")} for entry in inputs
        ],
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "fingerprint": hashlib.sha256(encoded).hexdigest(),
        **payload,
        "inputs": inputs,
    }


def verify_result(root, result):
    if not result:
        return False
    path = project_path(root, result["path"])
    return (
        path.is_file() and path.stat().st_size > 0 and digest(path) == result["sha256"]
    )


def plan_job(root, job, effective=None):
    key = job["id"]
    if not ASSET_ID.fullmatch(key):
        raise ValueError(f"Invalid render ID: {key}")
    try:
        current = snapshot(root, job)
    except FileNotFoundError as error:
        missing = Path(error.filename).relative_to(root).as_posix()
        entry = {"id": key, "status": "missing_input", "path": missing}
        if (candidate := (job.get("settings") or {}).get("candidate")) is not None:
            entry["candidate"] = candidate
        return entry
    base = {"id": key, **current}
    if (candidate := (job.get("settings") or {}).get("candidate")) is not None:
        base["candidate"] = candidate
    wanted = effective(job) if effective else None
    if wanted:
        base["effective"] = wanted
    directory = project_path(root, f"renders/{key}/attempts")
    retry_needed = False
    waiting = False
    elsewhere = None
    for path in sorted(directory.glob("v*.json")):
        attempt = read_object(project_path(root, path.relative_to(root).as_posix()))
        if attempt.get("schema_version") != 1:
            raise ValueError(f"Unsupported attempt schema: {path.name}")
        # Legacy receipts without a fingerprint cannot prove their inputs.
        if attempt.get("fingerprint") != current["fingerprint"]:
            continue
        state = attempt["status"]
        receipt = path.relative_to(root).as_posix()
        complete = not attempt.get("inputs_not_sent")
        if state == "succeeded" and complete and verify_result(root, attempt.get("result")):
            if wanted is None or same_backend(attempt, wanted):
                return {**base, "status": "reuse", "result": attempt["result"], "receipt": receipt}
            elsewhere = elsewhere or {
                "result": attempt["result"],
                "receipt": receipt,
                "made_by": attempt.get("effective") or {"backend": attempt.get("backend")},
            }
            continue
        if state in {"requested", "unknown"}:
            waiting = True
        elif state in {"failed", "succeeded"}:
            retry_needed = True
        elif state != "planned":
            raise ValueError(f"Unknown attempt status: {state}")
    if waiting:
        return {**base, "status": "reconcile"}
    if elsewhere:
        return {**base, "status": "other_backend", **elsewhere}
    return {**base, "status": "retry_needed" if retry_needed else "ready"}


def plan(root, plan_path, effective=None):
    root = root.resolve()
    data = read_object(project_path(root, plan_path))
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("Unsupported render plan schema")
    seen = set()
    jobs = []
    for job in data["jobs"]:
        key = (job["id"], (job.get("settings") or {}).get("candidate"))
        if key in seen:
            raise ValueError(f"Duplicate render ID: {job['id']}"
                             + (f" candidate {key[1]}" if key[1] is not None else ""))
        seen.add(key)
        jobs.append(plan_job(root, job, effective))
    return {"jobs": jobs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument(
        "--plan", default="renders/plan.json", help="project-relative plan path"
    )
    parser.add_argument("--backend", choices=BACKENDS,
                        help="compare matching results with what this backend would run")
    parser.add_argument("--command", help="the command template, with --backend command")
    args = parser.parse_args()
    effective = (lambda job: effective_settings(args.backend, job, args.command)) if args.backend else None
    try:
        result = plan(args.project, args.plan, effective)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not plan renders: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
