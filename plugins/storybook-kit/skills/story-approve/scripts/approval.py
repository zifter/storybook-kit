#!/usr/bin/env python3
"""Record and check the owner's approval of a book's manuscript.

  record <book> --by TEXT [--language L] [--date YYYY-MM-DD] [--note TEXT]
      writes manuscript_approval (the manuscript path and the SHA-256 of its
      read-aloud words) to project.json, at the top level for the primary text
      or in the translation
  check <book> [--primary | --language L] [--quiet]
      exit 0 when every requested text is approved and unchanged since

The audit (story-review/scripts/audit_project.py) imports this module to report
the approval section.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILLS / "story-review/scripts"))
sys.path.insert(0, str(SKILLS / "story-write/scripts"))
from project_files import project_path  # noqa: E402
from story_text import parse_manuscript  # noqa: E402

FIELD = "manuscript_approval"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def words_digest(path):
    """SHA-256 of the read-aloud words: title, scene IDs, headings, image descriptions
    and paragraphs. Character links, comments and line wrapping do not change it."""
    book = parse_manuscript(path.read_text(encoding="utf-8"))
    normal = json.dumps(book, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()


def texts(project):
    """(language, holder, manuscript pointer) for the primary text and every translation."""
    found = [(project.get("language"), project, (project.get("artifacts") or {}).get("manuscript"))]
    for entry in project.get("translations") or []:
        if isinstance(entry, dict):
            found.append((entry.get("language"), entry, entry.get("manuscript")))
    return found


def state(root, holder, manuscript):
    """Approval status of one text: approved, missing, stale or invalid."""
    approval = holder.get(FIELD)
    result = {"manuscript": manuscript, "status": "missing", "problem": None}
    if approval is None:
        return result
    if not isinstance(approval, dict):
        return {**result, "status": "invalid", "problem": f"{FIELD} must be an object"}
    approved = approval.get("manuscript")
    if not isinstance(approved, str) or not isinstance(approval.get("text_sha256"), str):
        return {**result, "status": "invalid", "problem": f"{FIELD} needs manuscript and text_sha256"}
    if not isinstance(approval.get("approved_on"), str) or not DATE.fullmatch(approval["approved_on"]):
        return {**result, "status": "invalid", "problem": f"{FIELD}.approved_on must be YYYY-MM-DD"}
    result["approved"] = approved
    result["approved_on"] = approval["approved_on"]
    try:
        path = project_path(root, manuscript)
    except (TypeError, ValueError) as error:
        return {**result, "status": "invalid", "problem": f"manuscript: {error}"}
    if not path.is_file():
        return {**result, "status": "invalid", "problem": f"{manuscript} does not exist"}
    if words_digest(path) != approval["text_sha256"]:
        problem = (
            f"{manuscript} changed after it was approved" if approved == manuscript
            else f"approved {approved}, but the words of the current manuscript {manuscript} differ"
        )
        return {**result, "status": "stale", "problem": problem}
    return {**result, "status": "approved"}


def states(root, project, languages=None):
    found = []
    for language, holder, manuscript in texts(project):
        if languages is not None and language not in languages:
            continue
        found.append({"language": language, **state(root, holder, manuscript)})
    return found


def has_renders(root):
    return any((root / "renders").glob("*/attempts/*.json"))


def audit(root, project, required=False):
    """The audit's approval section: problems for stale or invalid approvals,
    and for missing ones when required; a warning when renders exist without one."""
    found = states(root, project)
    problems, warnings = [], []
    for item in found:
        label = item["language"] or "primary"
        if item["status"] in ("stale", "invalid"):
            problems.append(f"{label}: {item['problem']}")
        elif item["status"] == "missing":
            if required:
                problems.append(f"{label}: manuscript {item['manuscript']} is not approved")
            elif item is found[0] and has_renders(root):
                warnings.append(f"{label}: render receipts exist, but the manuscript is not approved")
    statuses = {item["status"] for item in found}
    overall = (
        "invalid" if "invalid" in statuses
        else "stale" if "stale" in statuses
        else "approved" if statuses == {"approved"}
        else "missing" if statuses == {"missing"}
        else "partial"
    )
    return {"status": overall, "languages": found, "problems": problems, "warnings": warnings}


def write_project(root, project):
    text = json.dumps(project, indent=2, ensure_ascii=False) + "\n"
    handle, temporary = tempfile.mkstemp(dir=root, prefix=".project.", suffix=".json")
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(temporary, root / "project.json")


def record(root, project, language, by, date, note):
    holder = None
    for text_language, text_holder, manuscript in texts(project):
        if language is None and text_holder is project or language == text_language:
            holder = text_holder
            break
    if holder is None:
        raise ValueError(f"no text with language {language!r} in project.json")
    if not isinstance(manuscript, str):
        raise ValueError("the text has no manuscript to approve")
    path = project_path(root, manuscript)
    if not path.is_file():
        raise ValueError(f"{manuscript} does not exist")
    approval = {"manuscript": manuscript, "text_sha256": words_digest(path), "approved_by": by,
                "approved_on": date}
    check = root / "checks" / ("manuscript-" + path.name[: -len(".md")] + ".json")
    warnings = []
    if check.is_file():
        data = json.loads(check.read_text(encoding="utf-8"))
        if data.get("sha256") == digest(path):
            approval["check"] = check.relative_to(root).as_posix()
            approval["check_ok"] = bool(data.get("ok"))
            if not data.get("ok"):
                warnings.append(f"{approval['check']} has failed rules; the owner approved it anyway")
        else:
            warnings.append(f"{check.relative_to(root).as_posix()} was made for another text")
    else:
        warnings.append(f"no check report checks/{check.name}; run story_check.py report --write first")
    if note:
        approval["note"] = note
    holder[FIELD] = approval
    write_project(root, project)
    return {"language": language or project.get("language"), FIELD: approval, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("record", help="record the owner's approval of the current text")
    rec.add_argument("book", type=Path)
    rec.add_argument("--by", required=True, help="who approved, as the owner wants it recorded (e.g. 'owner')")
    rec.add_argument("--language", help="a translation's language (default: the primary text)")
    rec.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD (default: today)")
    rec.add_argument("--note", help="what was approved or asked to change")
    chk = sub.add_parser("check", help="exit 0 when the texts are approved and unchanged")
    chk.add_argument("book", type=Path)
    scope = chk.add_mutually_exclusive_group()
    scope.add_argument("--primary", action="store_true", help="only the primary text (the illustration gate)")
    scope.add_argument("--language", action="append", help="only these languages")
    chk.add_argument("--quiet", "-q", action="store_true", help="one line per text instead of JSON")
    args = parser.parse_args()
    root = args.book.resolve()
    try:
        project = json.loads((root / "project.json").read_text(encoding="utf-8"))
        if not isinstance(project, dict):
            raise ValueError("project.json must be an object")
        if args.command == "record":
            if not DATE.fullmatch(args.date):
                raise ValueError("--date must be YYYY-MM-DD")
            if not args.by.strip():
                raise ValueError("--by must not be empty")
            print(json.dumps(record(root, project, args.language, args.by.strip(), args.date, args.note),
                             indent=2, ensure_ascii=False))
            return
        languages = [project.get("language")] if args.primary else args.language
        found = states(root, project, languages)
        if not found:
            raise ValueError(f"no text with language {', '.join(languages)}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"approval: {error}\n")
    if args.quiet:
        for item in found:
            line = f"{item['language'] or 'primary'} {item['manuscript']}: {item['status']}"
            print(line + (f" ({item['problem']})" if item["problem"] else ""))
    else:
        print(json.dumps({"texts": found, "approved": all(i["status"] == "approved" for i in found)},
                         indent=2, ensure_ascii=False))
    if any(item["status"] != "approved" for item in found):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
