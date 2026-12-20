#!/usr/bin/env python3
"""Record an image produced outside generate.py (a host's own image tool or an MCP server).

A host call has a begin and a finish that share one receipt:

  record_attempt.py <book> <job-id> --begin                 check the job, open a `requested` receipt
                                                            with the frozen inputs, and print the
                                                            receipt, the prompt and the inputs to
                                                            attach, in order
  record_attempt.py <book> <job-id> --receipt v03 --image <file> [--not-sent <input-id> ...]
                                                            store the image on that receipt; name every
                                                            planned input the tool could not attach
  record_attempt.py <book> <job-id> --receipt v03 --failed "<reason>"
                                                            a failed or refused call
  record_attempt.py <book> <job-id> --receipt v03 --reconciled "<what was checked>"
                                                            an interrupted call that produced nothing

Without --receipt, --image and --failed open and resolve a new receipt in one step
(the 0.10 behaviour), and --reconciled resolves every unresolved receipt of the job.
--show prints the prompt and the inputs without opening a receipt. --candidate names
one of several candidates of the same job. --session (or $STORYBOOK_SESSION) records
the agent session that generated the image as `generator_session`; the fresh-eyes
review must come from another session.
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
import json
import re
from pathlib import Path

from attempts import UNRESOLVED, find_job, finish, now, open_receipt, plan, project_path, session_id, snapshot, write

RECEIPT_NAME = re.compile(r"v[0-9]+")


def call_details(root, job, receipt=None):
    details = {
        "prompt_file": str(project_path(root, job["prompt"])),
        "inputs_in_order": [
            {
                "role": entry["role"],
                "id": entry["id"],
                "path": str(project_path(root, entry["path"])),
            }
            for entry in job["inputs"]
        ],
        "checks": job.get("checks"),
    }
    if receipt is not None:
        details = {"receipt": receipt, **details}
    return details


def job_status(root, plan_path, job):
    """The plan status of this job (ready, reuse, reconcile, ...)."""
    candidate = (job.get("settings") or {}).get("candidate")
    for entry in plan(root, plan_path)["jobs"]:
        if entry["id"] == job["id"] and entry.get("candidate") == candidate:
            return entry
    return {"status": "ready"}


def begin(root, args, job):
    entry = job_status(root, args.plan, job)
    if entry["status"] == "reconcile":
        raise ValueError(f"{job['id']} has an unresolved call: resolve it with --receipt vNN --image or "
                         "--reconciled before starting another")
    if entry["status"] == "missing_input":
        raise ValueError(f"{job['id']}: missing input {entry['path']}")
    if entry["status"] == "reuse" and not args.new_candidate:
        raise ValueError(f"{job['id']} already has a result for the same inputs ({entry['result']['path']}); "
                         "select it, or pass --new-candidate to ask for another image")
    path, receipt = open_receipt(root, job, args.backend, session=session_id(args.session))
    receipt["status"] = "requested"
    receipt["requested_at"] = now()
    write(path, receipt)
    return call_details(root, job, path.relative_to(root).as_posix())


def open_existing(root, job, name):
    if not RECEIPT_NAME.fullmatch(name or ""):
        raise ValueError("--receipt expects a receipt name such as v03")
    path = project_path(root, f"renders/{job['id']}/attempts/{name}.json")
    if not path.is_file():
        raise ValueError(f"No receipt {path.relative_to(root).as_posix()}")
    receipt = json.loads(path.read_text(encoding="utf-8"))
    if receipt.get("status") not in UNRESOLVED:
        raise ValueError(f"{path.relative_to(root).as_posix()} is already {receipt.get('status')}")
    return path, receipt


def changed_inputs(root, job, receipt):
    """Inputs whose bytes changed between the begin and the finish of a host call."""
    try:
        current = snapshot(root, job)
    except FileNotFoundError as error:
        return [f"missing {Path(error.filename).name}"]
    if current["fingerprint"] == receipt.get("fingerprint"):
        return []
    before = {(i["role"], i["id"]): i["sha256"] for i in receipt.get("inputs", [])}
    after = {(i["role"], i["id"]): i["sha256"] for i in current["inputs"]}
    changed = [f"{role}:{key}" for (role, key) in sorted(before.keys() | after.keys())
               if before.get((role, key)) != after.get((role, key))]
    if current["prompt_sha256"] != receipt.get("prompt_sha256"):
        changed.insert(0, "prompt")
    return changed or ["settings"]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("project", type=Path)
    parser.add_argument("job")
    parser.add_argument("--plan", default="renders/plan.json")
    parser.add_argument("--candidate", help="the candidate name, when the job has several")
    parser.add_argument(
        "--backend",
        default="host-tool",
        help="name of the tool that produced the image",
    )
    parser.add_argument("--request-id")
    parser.add_argument("--receipt", help="finish this receipt (from --begin), for example v03")
    parser.add_argument("--session",
                        help="the agent session that generated the image (default: $STORYBOOK_SESSION); "
                             "recorded as generator_session")
    parser.add_argument("--not-sent", nargs="+", default=[], metavar="INPUT_ID",
                        help="planned inputs (by id) the tool could not attach; the result is then "
                             "not reused as if it had them")
    parser.add_argument("--new-candidate", action="store_true",
                        help="with --begin: ask for another image although a result for the same inputs exists")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--begin", action="store_true")
    action.add_argument("--image", type=Path)
    action.add_argument("--failed")
    action.add_argument("--show", action="store_true")
    action.add_argument("--reconciled", metavar="REASON",
                        help="the provider confirmed no image was produced for the unresolved calls")
    args = parser.parse_args()
    root = args.project.resolve()
    try:
        job = find_job(root, args.plan, args.job, args.candidate)
        if args.show:
            print(json.dumps(call_details(root, job), indent=2, ensure_ascii=False))
            return
        if args.begin:
            print(json.dumps(begin(root, args, job), indent=2, ensure_ascii=False))
            return
        if args.reconciled is not None:
            if not args.reconciled.strip():
                raise ValueError("--reconciled needs what was checked, for example 'no job in the provider log'")
            if args.receipt:
                paths = [open_existing(root, job, args.receipt)[0]]
            else:
                paths = sorted(project_path(root, f"renders/{args.job}/attempts").glob("v*.json"))
            resolved = []
            for path in paths:
                receipt = json.loads(path.read_text(encoding="utf-8"))
                if receipt.get("status") in UNRESOLVED:
                    finish(root, path, receipt, error=f"reconciled as not delivered: {args.reconciled}")
                    resolved.append(path.relative_to(root).as_posix())
            if not resolved:
                raise ValueError(f"{args.job} has no requested or unknown receipt to reconcile")
            print(json.dumps({"reconciled": resolved, "status": "failed"}, indent=2))
            return
        if args.image and not args.image.is_file():
            raise ValueError(f"No image at {args.image}")
        known = {entry["id"] for entry in job["inputs"]}
        unknown = [key for key in args.not_sent if key not in known]
        if unknown:
            raise ValueError(f"--not-sent: {', '.join(unknown)} is not an input of {args.job}")
        warnings = []
        if args.receipt:
            path, receipt = open_existing(root, job, args.receipt)
            changed = changed_inputs(root, job, receipt)
            if changed:
                receipt["inputs_changed_after_begin"] = changed
                warnings.append("inputs changed between --begin and the result: " + ", ".join(changed)
                                + "; the receipt keeps the inputs sent at the begin")
        else:
            path, receipt = open_receipt(root, job, args.backend, session=session_id(args.session))
            receipt["status"] = "requested"
            write(path, receipt)
        session = session_id(args.session)
        if session and not receipt.get("generator_session"):
            receipt["generator_session"] = session
        elif session and receipt["generator_session"] != session:
            warnings.append(f"the receipt was begun by session {receipt['generator_session']}; it is kept")
        if args.not_sent:
            receipt["inputs_not_sent"] = sorted(args.not_sent)
            warnings.append("not sent: " + ", ".join(sorted(args.not_sent))
                            + "; the result is recorded but not reused as a complete render")
        receipt = finish(root, path, receipt, args.image, args.failed, args.request_id)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not record the attempt: {error}\n")
    output = {
        "receipt": path.relative_to(root).as_posix(),
        "status": receipt["status"],
        "image": receipt.get("result", {}).get("path"),
    }
    if receipt.get("error"):
        output["error"] = receipt["error"]
    if receipt.get("unverified_output"):
        output["unverified_output"] = receipt["unverified_output"]
    if warnings:
        output["warnings"] = warnings
    print(json.dumps(output, indent=2, ensure_ascii=False))
    if receipt["status"] != "succeeded" and args.image:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
