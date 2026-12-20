#!/usr/bin/env python3
"""Record and check the owner's approval of a book's manuscript.

  record <book> --by TEXT [--language L] [--date YYYY-MM-DD] [--note TEXT]
      writes manuscript_approval (the manuscript path and the SHA-256 of its
      read-aloud words) to project.json, at the top level for the primary text
      or in the translation
  record <book> --cast --neutral-confirmed --by TEXT [--date YYYY-MM-DD] [--note TEXT]
      writes cast_approval: the art-book board's character turnaround sheets and
      the height line-up, with the SHA-256 of each image. --neutral-confirmed is
      required: the owner confirmed every turnaround face is neutral (identity, not
      mood), stored as neutral_faces_confirmed
  check <book> [--primary | --language L | --cast] [--quiet]
      exit 0 when every requested text (or the cast) is approved and unchanged since

The audit (story-review/scripts/audit_project.py) imports this module to report
the approval section.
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
import datetime
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILLS / "story-review/scripts"))
sys.path.insert(0, str(SKILLS / "story-write/scripts"))
from project_files import project_path  # noqa: E402
from story_text import parse_brief  # noqa: E402
from story_text import words_digest as text_digest  # noqa: E402

FIELD = "manuscript_approval"
CAST = "cast_approval"
LINEUP = ("lineup", "cast-lineup", "height-lineup")
EXPRESSIONS = "-expressions"
NEUTRAL = "neutral_faces_confirmed"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def words_digest(path):
    """SHA-256 of the read-aloud words: title, scene IDs, headings, image descriptions
    and paragraphs. Character links, comments and line wrapping do not change it."""
    return text_digest(path.read_text(encoding="utf-8"))


# Cast: turnaround sheets and the height line-up --------------------------------


def cast_items(root, project):
    """(board path, {card id: image path}) for the character cards and the line-up card
    of the active art-book board."""
    pointer = (project.get("artifacts") or {}).get("artbook_board")
    if not isinstance(pointer, str):
        raise ValueError("project.json has no artifacts.artbook_board")
    board_path = project_path(root, pointer)
    try:
        board = json.loads(board_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{pointer}: {error}") from None
    items = {}
    for item in board.get("items", []) if isinstance(board, dict) else []:
        if not isinstance(item, dict) or not isinstance(item.get("image"), str):
            continue
        if item.get("kind") == "character" or (item.get("kind") == "scene" and item.get("id") in LINEUP):
            items[item.get("id")] = item["image"]
    return pointer, items


def cast_state(root, project):
    """Status of the cast approval: approved, missing, stale or invalid."""
    approval = project.get(CAST)
    result = {"status": "missing", "problem": None}
    if approval is None:
        return result
    if not isinstance(approval, dict) or not isinstance(approval.get("items"), dict) \
            or not isinstance(approval.get("approved_on"), str) or not DATE.fullmatch(approval["approved_on"]):
        return {**result, "status": "invalid", "problem": f"{CAST} needs board, items and approved_on"}
    result.update(board=approval.get("board"), approved_on=approval["approved_on"])
    try:
        board, items = cast_items(root, project)
    except ValueError as error:
        return {**result, "status": "invalid", "problem": str(error)}
    changed = []
    for item_id, image in items.items():
        recorded = approval["items"].get(item_id)
        try:
            path = project_path(root, image)
        except (TypeError, ValueError):
            path = None
        if recorded is None:
            changed.append(f"{item_id} is new")
        elif path is None or not path.is_file() or digest(path) != recorded:
            changed.append(f"{item_id} changed")
    changed += [f"{item_id} was removed" for item_id in approval["items"] if item_id not in items]
    if changed:
        return {**result, "status": "stale", "problem": "since the cast approval: " + ", ".join(changed)}
    if approval.get(NEUTRAL) is not True:
        return {**result, "status": "unconfirmed",
                "problem": "the owner has not confirmed that the turnaround faces are neutral: check them, "
                           "then record --cast --neutral-confirmed again"}
    return {**result, "status": "approved"}


def record_cast(root, project, by, date, note, neutral=False):
    if not neutral:
        raise ValueError("ask the owner whether every turnaround sheet, its face close-up included, shows a "
                         "neutral face (level brows, eyes forward, mouth closed and relaxed, head straight); "
                         "redraw the sheets that do not, then pass --neutral-confirmed")
    board, items = cast_items(root, project)
    characters = [item for item in items if item not in LINEUP]
    if not characters:
        raise ValueError(f"{board} has no character cards (turnaround sheets) with an image")
    if not any(item in LINEUP for item in items):
        raise ValueError(f"{board} has no height line-up: add a scene card with id 'lineup'")
    hashes = {}
    for item_id, image in items.items():
        path = project_path(root, image)
        if not path.is_file():
            raise ValueError(f"{item_id}: {image} does not exist")
        hashes[item_id] = digest(path)
    approval = {"board": board, "items": hashes, "approved_by": by, "approved_on": date, NEUTRAL: True}
    if note:
        approval["note"] = note
    project[CAST] = approval
    add_event(project, "cast", approval)
    write_project(root, project)
    main = main_characters(root, project) or [i for i in characters if not i.endswith(EXPRESSIONS)]
    warnings = [f"{character}: no expression sheet (a character card '{character}{EXPRESSIONS}')"
                for character in main if f"{character}{EXPRESSIONS}" not in items]
    return {CAST: approval, "warnings": warnings}


def main_characters(root, project):
    """Character IDs of the register that are visible in two scenes or more."""
    pointer = (project.get("artifacts") or {}).get("characters")
    try:
        register = json.loads(project_path(root, pointer).read_text(encoding="utf-8")) if pointer else {}
    except (OSError, ValueError, TypeError):
        return []
    counts = {}
    for entry in (register.get("scenes") or {}).values() if isinstance(register, dict) else []:
        for visible in entry.get("visible", []) if isinstance(entry, dict) else []:
            if isinstance(visible, dict) and visible.get("character"):
                counts[visible["character"]] = counts.get(visible["character"], 0) + 1
    return sorted(character for character, count in counts.items() if count >= 2)


def brief_of(root, project):
    """The parsed current brief, or None."""
    pointer = (project.get("artifacts") or {}).get("brief")
    candidates = []
    if isinstance(pointer, str):
        try:
            candidates.append(project_path(root, pointer))
        except ValueError:
            pass
    found = sorted(((int(m[1]), path) for path in (root / "brief").glob("v*.md")
                    if (m := re.fullmatch(r"v(\d+)\.md", path.name))), reverse=True)
    candidates += [path for _, path in found]
    for path in candidates:
        if path.is_file() and path.parent.name == "brief":
            return parse_brief(path.read_text(encoding="utf-8"))
    return None


def requested_languages(root, project):
    """Translation languages the confirmed brief asks for and the owner has not deferred."""
    brief = brief_of(root, project)
    if not brief or brief["status"] != "confirmed":
        return []
    deferred = set(brief.get("deferred_languages") or [])
    return [language for language in brief["languages"][1:] if language not in deferred]


def check_path(root, manuscript):
    name = Path(manuscript).name
    return root / "checks" / ("manuscript-" + name[: -len(".md")] + ".json")


def report_state(root, manuscript):
    """(ok, reason): is there a current, passing check report for this manuscript?"""
    try:
        path = project_path(root, manuscript)
    except (TypeError, ValueError):
        return False, "invalid manuscript path"
    check = check_path(root, manuscript)
    relative = check.relative_to(root).as_posix()
    try:
        data = json.loads(check.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, f"no check report {relative}"
    if not path.is_file() or data.get("sha256") != digest(path):
        return False, f"{relative} was made for another text"
    changed = changed_inputs(root, data)
    if changed:
        return False, f"{relative} is stale: {', '.join(changed)} changed since"
    if not data.get("ok"):
        return False, f"{relative} has failed rules"
    return True, relative


def changed_inputs(root, report):
    changed = []
    for key, item in (report.get("inputs") or {}).items():
        if key in ("manuscript", "rules") or not isinstance(item, dict):
            continue
        try:
            path = project_path(root, item.get("path", ""))
        except (TypeError, ValueError):
            changed.append(key)
            continue
        if not path.is_file() or digest(path) != item.get("sha256"):
            changed.append(key)
    return changed


def texts(project):
    """(language, holder, manuscript pointer) for the primary text and every translation."""
    found = [(project.get("language"), project, (project.get("artifacts") or {}).get("manuscript"))]
    for entry in project.get("translations") or []:
        if isinstance(entry, dict):
            found.append((entry.get("language"), entry, entry.get("manuscript")))
    return found


def state(root, holder, manuscript, primary=None):
    """Approval status of one text: approved, missing, stale or invalid. ``primary`` is the
    primary manuscript's path for a translation, to notice a changed source."""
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
    source = approval.get("source_text_sha256")
    if isinstance(source, str) and primary is not None and primary.is_file() and words_digest(primary) != source:
        return {**result, "status": "stale",
                "problem": "the primary text changed since this translation was approved: compare it again"}
    return {**result, "status": "approved"}


def primary_path(root, project):
    pointer = (project.get("artifacts") or {}).get("manuscript")
    try:
        return project_path(root, pointer) if isinstance(pointer, str) else None
    except ValueError:
        return None


def states(root, project, languages=None, requested=True):
    """One entry per text; with ``requested``, also a `missing` entry for each language the
    brief asks for (or ``languages`` names) that has no text yet."""
    found = []
    primary = primary_path(root, project)
    for index, (language, holder, manuscript) in enumerate(texts(project)):
        if languages is not None and language not in languages:
            continue
        found.append({"language": language, **state(root, holder, manuscript, primary if index else None)})
    if requested:
        known = {item["language"] for item in found} | {t[0] for t in texts(project)}
        wanted = list(languages) if languages is not None else requested_languages(root, project)
        for language in wanted:
            if language not in known:
                found.append({"language": language, "manuscript": None, "status": "missing",
                              "problem": f"{language} is requested but has no translation"})
                known.add(language)
    return found


def has_renders(root):
    return any((root / "renders").glob("*/attempts/*.json"))


def audit(root, project, required=False):
    """The audit's approval section: problems for stale or invalid approvals,
    and for missing ones when required; a warning when renders exist without one."""
    found = states(root, project)
    problems, warnings = [], []
    brief = brief_of(root, project)
    supplied = bool(brief) and brief.get("text_mode") == "supplied"
    for index, item in enumerate(found):
        label = item["language"] or "primary"
        if item["status"] in ("stale", "invalid"):
            problems.append(f"{label}: {item['problem']}")
        elif item["status"] == "missing":
            if required:
                problems.append(f"{label}: {item['problem']}" if item["manuscript"] is None
                                else f"{label}: manuscript {item['manuscript']} is not approved")
            elif has_renders(root):
                warnings.append(f"{label}: render receipts exist, but " + (
                    "the manuscript is not approved" if item["manuscript"] else "there is no translation yet"))
        elif item["status"] == "approved" and required and not (index == 0 and supplied):
            ok, reason = report_state(root, item["manuscript"])
            if not ok:
                problems.append(f"{label}: no current passing check for {item['manuscript']} ({reason}); "
                                "fix and check again, or record the owner's override of the exact rule")
    primary = project.get(FIELD) if isinstance(project.get(FIELD), dict) else None
    if primary and found and found[0]["status"] == "approved":
        if primary.get("check_ok") is False:
            warnings.append(f"primary: approved over failed rules in {primary.get('check')}")
        if primary.get("overrides"):
            warnings.append(f"primary: the owner overrode {', '.join(primary['overrides'])}")
        early = renders_before(root, primary["approved_on"])
        if early:
            warnings.append(f"primary: {early} render receipt(s) predate the approval of {primary['approved_on']}")
    for item in found[1:]:
        holder = next((t for t in project.get("translations") or []
                       if isinstance(t, dict) and t.get("language") == item["language"]), {})
        if item["status"] == "approved" and (holder.get(FIELD) or {}).get("check_ok") is False:
            warnings.append(f"{item['language']}: approved over failed checks")
    statuses = {item["status"] for item in found}
    overall = (
        "invalid" if "invalid" in statuses
        else "stale" if "stale" in statuses
        else "approved" if statuses == {"approved"}
        else "missing" if statuses == {"missing"}
        else "partial"
    )
    cast = cast_state(root, project) if (project.get("artifacts") or {}).get("artbook_board") else None
    if cast and cast["status"] in ("stale", "invalid", "unconfirmed"):
        warnings.append(f"cast: {cast['problem']}")
    result = {"status": overall, "languages": found, "problems": problems, "warnings": warnings}
    if cast is not None:
        result["cast"] = cast
    return result


def renders_before(root, approved_on):
    """Render receipts created before the approval date."""
    count = 0
    for receipt in (root / "renders").glob("*/attempts/*.json"):
        try:
            created = json.loads(receipt.read_text(encoding="utf-8")).get("created_at")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(created, str) and created[:10] < approved_on:
            count += 1
    return count


HISTORY = "approval_history"


def add_event(project, kind, approval, language=None):
    """Append an approval event with the exact time it was recorded. The approval fields
    keep only the latest decision; the history keeps every one, for the retrospective."""
    import datetime

    event = {"kind": kind, "recorded_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    if language:
        event["language"] = language
    for key in ("manuscript", "text_sha256", "board", "approved_by", "approved_on"):
        if key in approval:
            event[key] = approval[key]
    history = project.get(HISTORY)
    project[HISTORY] = (history if isinstance(history, list) else []) + [event]


def write_project(root, project):
    text = json.dumps(project, indent=2, ensure_ascii=False) + "\n"
    handle, temporary = tempfile.mkstemp(dir=root, prefix=".project.", suffix=".json")
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(temporary, root / "project.json")


def record(root, project, language, by, date, note, expect=None):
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
    current = words_digest(path)
    if expect and expect != current:
        raise ValueError(f"{manuscript} changed since it was shown to the owner (expected {expect[:12]}, "
                         f"now {current[:12]}): show the current text again")
    approval = {"manuscript": manuscript, "text_sha256": current, "approved_by": by,
                "approved_on": date}
    if holder is not project:
        primary = primary_path(root, project)
        if primary is not None and primary.is_file():
            approval["source_text_sha256"] = words_digest(primary)
    check = root / "checks" / ("manuscript-" + path.name[: -len(".md")] + ".json")
    warnings = []
    if check.is_file():
        data = json.loads(check.read_text(encoding="utf-8"))
        stale_inputs = changed_inputs(root, data)
        if data.get("sha256") == digest(path) and stale_inputs:
            warnings.append(f"{check.relative_to(root).as_posix()} is stale: {', '.join(stale_inputs)} changed "
                            "since; run the check again")
        elif data.get("sha256") == digest(path):
            approval["check"] = check.relative_to(root).as_posix()
            approval["check_ok"] = bool(data.get("ok"))
            overridden = (data.get("score") or {}).get("overridden") or []
            if overridden:
                approval["overrides"] = list(overridden)
            if not data.get("ok"):
                warnings.append(f"{approval['check']} has failed rules; the owner approved it anyway")
        else:
            warnings.append(f"{check.relative_to(root).as_posix()} was made for another text")
    else:
        warnings.append(f"no check report checks/{check.name}; run story_check.py report --write first")
    if note:
        approval["note"] = note
    holder[FIELD] = approval
    add_event(project, "manuscript", approval, language or project.get("language"))
    write_project(root, project)
    return {"language": language or project.get("language"), FIELD: approval, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("record", help="record the owner's approval of the current text")
    rec.add_argument("book", type=Path)
    rec.add_argument("--by", default="owner", help="who approved, as the owner wants it recorded (default: owner)")
    rec.add_argument("--expect", help="text_sha256 of the version shown to the owner; refuse if the words changed since")
    rec.add_argument("--language", help="a translation's language (default: the primary text)")
    rec.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD (default: today)")
    rec.add_argument("--note", help="what was approved or asked to change")
    rec.add_argument("--cast", action="store_true",
                     help="approve the cast: turnaround sheets and the height line-up on the active board")
    rec.add_argument("--neutral-confirmed", action="store_true",
                     help="with --cast (required): the owner confirmed every turnaround face is neutral")
    chk = sub.add_parser("check", help="exit 0 when the texts are approved and unchanged")
    chk.add_argument("book", type=Path)
    scope = chk.add_mutually_exclusive_group()
    scope.add_argument("--primary", action="store_true", help="only the primary text (the illustration gate)")
    scope.add_argument("--language", action="append", help="only these languages")
    scope.add_argument("--cast", action="store_true",
                       help="the cast approval (turnaround sheets and line-up) instead of the texts")
    chk.add_argument("--quiet", "-q", action="store_true", help="one line per text instead of JSON")
    args = parser.parse_args()
    root = args.book.resolve()
    try:
        project = json.loads((root / "project.json").read_text(encoding="utf-8"))
        if not isinstance(project, dict):
            raise ValueError("project.json must be an object")
        if args.command == "record":
            try:
                datetime.date.fromisoformat(args.date if DATE.fullmatch(args.date) else "")
            except ValueError:
                raise ValueError("--date must be a real date as YYYY-MM-DD") from None
            if not args.by.strip():
                raise ValueError("--by must not be empty")
            if args.cast:
                if args.language:
                    raise ValueError("--cast and --language exclude each other")
                print(json.dumps(record_cast(root, project, args.by.strip(), args.date, args.note,
                                             args.neutral_confirmed),
                                 indent=2, ensure_ascii=False))
                return
            print(json.dumps(record(root, project, args.language, args.by.strip(), args.date, args.note,
                                    args.expect),
                             indent=2, ensure_ascii=False))
            return
        if args.cast:
            cast = cast_state(root, project)
            if args.quiet:
                print(f"cast: {cast['status']}" + (f" ({cast['problem']})" if cast["problem"] else ""))
            else:
                print(json.dumps({"cast": cast, "approved": cast["status"] == "approved"},
                                 indent=2, ensure_ascii=False))
            if cast["status"] != "approved":
                raise SystemExit(1)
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
