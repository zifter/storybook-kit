#!/usr/bin/env python3
"""Compare render jobs with local attempt records without calling a generator."""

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


def plan_job(root, job):
    key = job["id"]
    if not ASSET_ID.fullmatch(key):
        raise ValueError(f"Invalid render ID: {key}")
    try:
        current = snapshot(root, job)
    except FileNotFoundError as error:
        missing = Path(error.filename).relative_to(root).as_posix()
        return {"id": key, "status": "missing_input", "path": missing}
    base = {"id": key, **current}
    directory = project_path(root, f"renders/{key}/attempts")
    retry_needed = False
    waiting = False
    for path in sorted(directory.glob("*.json")):
        attempt = read_object(project_path(root, path.relative_to(root).as_posix()))
        if attempt.get("schema_version") != 1:
            raise ValueError(f"Unsupported attempt schema: {path.name}")
        # Legacy receipts without a fingerprint cannot prove their inputs.
        if attempt.get("fingerprint") != current["fingerprint"]:
            continue
        state = attempt["status"]
        if state == "succeeded" and verify_result(root, attempt.get("result")):
            return {**base, "status": "reuse", "result": attempt["result"]}
        if state in {"requested", "unknown"}:
            waiting = True
        elif state in {"failed", "succeeded"}:
            retry_needed = True
        elif state != "planned":
            raise ValueError(f"Unknown attempt status: {state}")
    decision = "reconcile" if waiting else "retry_needed" if retry_needed else "ready"
    return {**base, "status": decision}


def plan(root, plan_path):
    root = root.resolve()
    data = read_object(project_path(root, plan_path))
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("Unsupported render plan schema")
    seen = set()
    jobs = []
    for job in data["jobs"]:
        if job["id"] in seen:
            raise ValueError(f"Duplicate render ID: {job['id']}")
        seen.add(job["id"])
        jobs.append(plan_job(root, job))
    return {"jobs": jobs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument(
        "--plan", default="renders/plan.json", help="project-relative plan path"
    )
    args = parser.parse_args()
    try:
        result = plan(args.project, args.plan)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not plan renders: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
