#!/usr/bin/env python3
"""Record an image produced outside generate.py (a host's own image tool or an MCP server).

  record_attempt.py <book> <job-id> --image <file>          store it and mark the attempt succeeded
  record_attempt.py <book> <job-id> --failed "<reason>"     record a failed or refused call
  record_attempt.py <book> <job-id> --show                  print the prompt and the inputs to attach
  record_attempt.py <book> <job-id> --reconciled "<what was checked>"
                                                            mark the job's unresolved (requested or
                                                            unknown) receipts as not delivered

Run --show before calling the tool, so the call uses exactly the planned prompt
and reference images, in order.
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
from pathlib import Path

from attempts import find_job, finish, open_receipt, project_path, write


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("project", type=Path)
    parser.add_argument("job")
    parser.add_argument("--plan", default="renders/plan.json")
    parser.add_argument(
        "--backend",
        default="host-tool",
        help="name of the tool that produced the image",
    )
    parser.add_argument("--request-id")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--image", type=Path)
    action.add_argument("--failed")
    action.add_argument("--show", action="store_true")
    action.add_argument("--reconciled", metavar="REASON",
                        help="the provider confirmed no image was produced for the unresolved calls")
    args = parser.parse_args()
    root = args.project.resolve()
    try:
        job = find_job(root, args.plan, args.job)
        if args.show:
            print(
                json.dumps(
                    {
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
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return
        if args.reconciled is not None:
            if not args.reconciled.strip():
                raise ValueError("--reconciled needs what was checked, for example 'no job in the provider log'")
            resolved = []
            for path in sorted(project_path(root, f"renders/{args.job}/attempts").glob("v*.json")):
                receipt = json.loads(path.read_text(encoding="utf-8"))
                if receipt.get("status") in ("requested", "unknown"):
                    finish(root, path, receipt, error=f"reconciled as not delivered: {args.reconciled}")
                    resolved.append(path.relative_to(root).as_posix())
            if not resolved:
                raise ValueError(f"{args.job} has no requested or unknown receipt to reconcile")
            print(json.dumps({"reconciled": resolved, "status": "failed"}, indent=2))
            return
        if args.image and not args.image.is_file():
            raise ValueError(f"No image at {args.image}")
        path, receipt = open_receipt(root, job, args.backend)
        receipt["status"] = "requested"
        write(path, receipt)
        receipt = finish(root, path, receipt, args.image, args.failed, args.request_id)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not record the attempt: {error}\n")
    print(
        json.dumps(
            {
                "receipt": path.relative_to(root).as_posix(),
                "status": receipt["status"],
                "image": receipt.get("result", {}).get("path"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
