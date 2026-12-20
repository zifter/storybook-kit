"""The Kit's own scripts, imported from the plugin's skills folder next to Studio.

Studio reports what the Kit's scripts would report (approval status, story stage,
manuscript parsing, the project audit) instead of reimplementing those rules. The
skills ship in the same plugin folder, so they are always the matching version.
"""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"
SCRIPT_DIRS = (
    "story-write/scripts",
    "story-review/scripts",
    "story-approve/scripts",
    "story-render/scripts",
)
AUDIT = SKILLS / "story-review/scripts/audit_project.py"
AUDIT_TIMEOUT = 60


def _import(name: str):
    for directory in SCRIPT_DIRS:
        path = str(SKILLS / directory)
        if path not in sys.path:
            sys.path.append(path)
    return __import__(name)


def story_text():
    return _import("story_text")


def approval():
    return _import("approval")


def story_check():
    return _import("story_check")


def board_schema():
    """The art-book board and character register schema shared with the audit."""
    return _import("board_schema")


def board_problems(board) -> list[str]:
    return board_schema().board_problems(board)


def register_problems(register, board=None) -> list[str]:
    return board_schema().register_problems(register, board)


def parse_manuscript(text: str) -> dict:
    """Title and scenes of read-aloud paragraphs, as the approval digest sees them."""
    return story_text().parse_manuscript(text)


def read_aloud(text: str) -> str:
    """Paragraph text without link syntax or emphasis, whitespace collapsed."""
    return " ".join(story_text().read_aloud_text(text).split())


def book_status(folder: Path) -> dict | None:
    """`story_check.py status`: stages and the next step, or None when it cannot run."""
    module = story_check()
    try:
        return module.status(module.Book(folder))
    except (module.CheckError, OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def approvals(folder: Path, project: dict) -> list[dict]:
    """`approval.py check`: one entry per language, primary first."""
    return approval().states(folder, project)


def check_report(folder: Path, manuscript: str) -> dict:
    """The text's self-check (`story_check.py report --write`): ok and the report or reason."""
    try:
        ok, detail = approval().report_state(folder, manuscript)
    except (AttributeError, OSError, ValueError, TypeError) as error:
        return {"ok": None, "detail": str(error)}
    return {"ok": ok, "detail": detail}


def cast_approval(folder: Path, project: dict) -> dict:
    return approval().cast_state(folder, project)


def run_audit(folder: Path, require_approval: bool) -> dict:
    """Run `audit_project.py --quiet`; returns ok, problems, the command and when it ran."""
    command = [sys.executable, "-B", str(AUDIT), str(folder), "--quiet"]
    if require_approval:
        command.append("--require-approval")
    label = "audit_project.py --quiet" + (" --require-approval" if require_approval else "")
    result = {"command": label, "checked_at": datetime.now(UTC).isoformat(timespec="seconds")}
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=AUDIT_TIMEOUT, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {**result, "ran": False, "ok": False, "problems": [], "error": str(error)}
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    if not lines or not lines[0].startswith("audit "):
        error = (done.stderr or done.stdout).strip().splitlines()
        return {
            **result,
            "ran": False,
            "ok": False,
            "problems": [],
            "error": error[-1] if error else f"exit status {done.returncode}",
        }
    return {**result, "ran": True, "ok": done.returncode == 0, "problems": lines[1:]}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))
