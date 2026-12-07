"""Shared helpers for attempt receipts written by the image-generation skill."""

import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-render/scripts"))

from plan_renders import plan, snapshot
from store_image import store
from style_status import project_path, read_object

__all__ = ["plan", "project_path", "read_object", "snapshot", "store"]

RECEIPT = re.compile(r"v([0-9]+)\.json$")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def find_job(root, plan_path, job_id):
    data = read_object(project_path(root, plan_path))
    for job in data["jobs"]:
        if job["id"] == job_id:
            return job
    raise ValueError(f"No job {job_id!r} in {plan_path}")


def open_receipt(root, job, backend):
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
    write(path, receipt)
    return path, receipt


def write(path, receipt):
    path.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def finish(root, path, receipt, image=None, error=None, request_id=None, status=None):
    """Store the image (if any) and resolve the receipt."""
    if request_id:
        receipt["request_id"] = request_id
    if image is not None and Path(image).is_file():
        receipt["result"] = store(root, Path(image))
        receipt["status"] = "succeeded"
    else:
        receipt["status"] = status or "failed"
        if error:
            receipt["error"] = str(error)[-2000:]
    receipt["finished_at"] = now()
    write(path, receipt)
    return receipt
