"""Shared helpers for attempt receipts written by the image-generation skill."""

import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-render/scripts"))

from plan_renders import digest, effective_settings, plan, snapshot
from store_image import store
from style_status import project_path, read_object

__all__ = ["effective_settings", "plan", "project_path", "read_object", "snapshot", "store"]

RECEIPT = re.compile(r"v([0-9]+)\.json$")
UNRESOLVED = ("requested", "unknown")
SESSION_ENV = "STORYBOOK_SESSION"


def session_id(value=None):
    """The generating agent session: --session, else $STORYBOOK_SESSION, else None.
    The review record compares it with the reviewer's session."""
    value = (value if value is not None else os.environ.get(SESSION_ENV, "")).strip()
    return value or None


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def job_key(job):
    """A job is named by its ID and, for an extra candidate, its `settings.candidate`."""
    return job["id"], (job.get("settings") or {}).get("candidate")


def find_job(root, plan_path, job_id, candidate=None):
    data = read_object(project_path(root, plan_path))
    found = [job for job in data["jobs"] if job["id"] == job_id]
    if candidate is not None:
        found = [job for job in found if job_key(job)[1] == candidate]
    if not found:
        raise ValueError(f"No job {job_id!r}" + (f" candidate {candidate!r}" if candidate else "")
                         + f" in {plan_path}")
    if len(found) > 1:
        names = ", ".join(str(job_key(job)[1]) for job in found)
        raise ValueError(f"{job_id} has several candidates in {plan_path} ({names}): name one with --candidate")
    return found[0]


def approval_digest(root):
    """The primary text's approved words at the time of the call, for the retrospective."""
    try:
        project = read_object(root / "project.json")
    except (OSError, ValueError, TypeError):
        return None
    approval = project.get("manuscript_approval")
    return approval.get("text_sha256") if isinstance(approval, dict) else None


def open_receipt(root, job, backend, effective=None, session=None):
    """Create the next receipt for a job in the `planned` state and return its path."""
    folder = project_path(root, f"renders/{job['id']}/attempts")
    folder.mkdir(parents=True, exist_ok=True)
    numbers = [
        int(m[1]) for p in folder.glob("v*.json") if (m := RECEIPT.search(p.name))
    ]
    while True:
        path = folder / f"v{max(numbers, default=0) + 1:02d}.json"
        try:
            with path.open("x", encoding="utf-8"):
                break
        except FileExistsError:
            numbers.append(max(numbers, default=0) + 1)
    current = snapshot(root, job)
    receipt = {
        "schema_version": 1,
        "fingerprint": current["fingerprint"],
        "generator": job["generator"],
        "backend": backend,
        "settings": current["settings"],
        "prompt": job["prompt"],
        "prompt_sha256": current["prompt_sha256"],
        "inputs": current["inputs"],
        "style_used": job.get("style_used"),
        "checks": job.get("checks"),
        "status": "planned",
        "created_at": now(),
    }
    if effective is not None:
        receipt["effective"] = effective
    if session:
        receipt["generator_session"] = session
    if job.get("checks"):
        try:
            receipt["checks_sha256"] = digest(project_path(root, job["checks"]))
        except (OSError, ValueError):
            pass
    approved = approval_digest(root)
    if approved:
        receipt["approved_text_sha256"] = approved
    write(path, receipt)
    return path, receipt


def write(path, receipt):
    path.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def keep_output(root, path, image):
    """Copy an output that failed verification next to its receipt, so it is not lost."""
    target = path.with_suffix(".output")
    try:
        shutil.copyfile(image, target)
    except OSError:
        return None
    return target.relative_to(root).as_posix()


def finish(root, path, receipt, image=None, error=None, request_id=None, status=None):
    """Store the image (if any) and resolve the receipt.

    An output that is not a complete PNG, JPEG or WebP never leaves the receipt
    unresolved: it is resolved as `failed` with the reason, and the bytes are kept as
    `vNN.output` beside the receipt for inspection."""
    if request_id:
        receipt["request_id"] = request_id
    if image is not None and Path(image).is_file():
        try:
            receipt["result"] = store(root, Path(image))
            receipt["status"] = "succeeded"
        except (OSError, ValueError) as problem:
            receipt["status"] = "failed"
            receipt["error"] = f"the output could not be stored: {problem}"[-2000:]
            kept = keep_output(root, path, Path(image))
            if kept:
                receipt["unverified_output"] = kept
    else:
        receipt["status"] = status or "failed"
        if error:
            receipt["error"] = str(error)[-2000:]
    receipt["finished_at"] = now()
    write(path, receipt)
    return receipt
