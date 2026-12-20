#!/usr/bin/env python3
"""Write and check the fresh-eyes review record of a scene image (vNN.review.json).

  start <book> <scene> --session ID [--agent NAME] [--receipt renders/<job>/attempts/vNN.json]
      write the blind record next to the receipt of the scene's selected image (or of
      --receipt): the image's SHA-256, the generator session from the receipt, the
      reviewer, and one empty `faces` entry per visible character and one `hands`
      entry per character whose hands the spec puts to work. It holds no planned
      emotions and no checks: describe what the image shows first.
  compare <book> <scene> [--receipt ...]
      once every face and hand is described, add the planned emotion of each
      character and every line of the attempt's checks.json with an empty verdict
  check <book> [--scene S01 ...] [--quiet]
      exit 1 unless every selected scene image has a complete record that passes
      (the audit's `review` and `faces` sections, with --require-review)

The record format is in story-workflow/references/project.md (Review records). The
reviewer is a different agent session from the one that generated the image: the
record fails when `reviewer.session` equals the receipt's `generator_session`.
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
import json
import re
from collections import defaultdict
from pathlib import Path

from edition_assets import digest, selections
from project_files import project_path, read_project, scene_ids

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-render/scripts"))
import expressions  # noqa: E402

SCHEMA_VERSION = 1
FACE_FIELDS = ("brows", "gaze", "mouth", "tilt")
VERDICTS = ("pass", "fail", "cannot_check")
CHECK_KEYS = ("must_show", "hands", "continuity", "must_not_show")
# A character's face repeats when one observed (brows, gaze, mouth) is in at least
# REPEAT_MINIMUM scenes and in more than REPEAT_COUNT of them or REPEAT_SHARE of the
# character's reviewed scenes.
REPEAT_MINIMUM = 3
REPEAT_COUNT = 3
REPEAT_SHARE = 0.3


def record_path(selected):
    """The review record beside the receipt (or, without one, beside the image)."""
    attempt = selected.get("attempt")
    if isinstance(attempt, str) and attempt.startswith("renders/") and attempt.endswith(".json"):
        return attempt[: -len(".json")] + ".review.json"
    image = selected.get("image") or ""
    return image.rsplit(".", 1)[0] + ".review.json"


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def normal(text):
    """Lowercase words only: "Pursed 'O'" and "pursed o" are one mouth."""
    return " ".join(re.findall(r"[^\W_]+", str(text or "").lower()))


def register_of(root, project):
    pointer = (project.get("artifacts") or {}).get("characters")
    if not isinstance(pointer, str):
        return {}
    return read_json(project_path(root, pointer)) or {}


def visible_in(register, scene):
    entry = (register.get("scenes") or {}).get(scene) or {}
    return list(dict.fromkeys(
        v["character"] for v in entry.get("visible", []) if isinstance(v, dict) and v.get("character")
    ))


def latest_spec_text(root, scene):
    folder = root / "scenes" / scene
    found = [(int(m[1]), p) for p in folder.glob("spec-v*.md") if (m := re.fullmatch(r"spec-v(\d+)\.md", p.name))]
    return max(found)[1].read_text(encoding="utf-8") if found else ""


def spec_sections(text):
    parts = re.split(r"^## +(.+?)\s*$", text, flags=re.MULTILINE)
    return {title.strip().lower(): body for title, body in zip(parts[1::2], parts[2::2])}


def bullets(body):
    return [line.strip()[2:].strip() for line in (body or "").splitlines()
            if line.strip().startswith(("- ", "* "))]


def attempt_checks(root, receipt):
    """The frozen checks.json of the attempt, or None."""
    pointer = (receipt or {}).get("checks")
    if not isinstance(pointer, str):
        return None
    try:
        return read_json(project_path(root, pointer))
    except ValueError:
        return None


def check_lines(checks):
    lines = []
    for key in CHECK_KEYS:
        for line in (checks or {}).get(key) or []:
            if isinstance(line, str) and line not in lines:
                lines.append(line)
    return lines


def plan_of(root, scene, register, checks):
    """{character: {"emotion", "hands"}} from the frozen checks, else the latest spec."""
    names = expressions.character_names(register)
    visible = visible_in(register, scene)
    if checks and isinstance(checks.get("people"), list):
        return {p["character"]: {"emotion": p.get("emotion"), "hands": bool(p.get("hands"))}
                for p in checks["people"] if isinstance(p, dict) and p.get("character")}
    text = latest_spec_text(root, scene)
    found = spec_sections(text)
    must = bullets(found.get("must show"))
    emotions = expressions.emotion_lines(must, names)
    hands = expressions.hands_needed([found.get("render brief", ""), *must], visible, names)
    return {c: {"emotion": (emotions.get(c) or {}).get("emotion"), "hands": c in hands} for c in visible}


def overridden(record, key):
    for item in record.get("overrides") or []:
        if isinstance(item, dict) and item.get("check") == key and item.get("by") == "owner" \
                and str(item.get("note") or "").strip():
            return True
    return False


def hand_defects(entry):
    defects = []
    fingers = entry.get("fingers")
    if isinstance(fingers, list) and any(f != 5 for f in fingers):
        defects.append("fingers " + ", ".join(str(f) for f in fingers))
    if entry.get("mirrored_copy") is True:
        defects.append("mirrored copy")
    if entry.get("left_right_clear") is False:
        defects.append("left/right unclear")
    if entry.get("palm_side_consistent") is False:
        defects.append("palm side inconsistent with the action")
    if entry.get("on_correct_arm") is False:
        defects.append("hand on the wrong arm")
    return defects


def record_problems(root, scene, selected, register, record, receipt):
    """(problems, warnings) of one review record against the selected image."""
    problems, warnings = [], []
    say = problems.append
    if record.get("schema_version") != SCHEMA_VERSION:
        say(f"{scene}: the review record needs schema_version {SCHEMA_VERSION}")
    try:
        image = project_path(root, selected.get("image") or "")
        current = digest(image) if image.is_file() else None
    except ValueError:
        current = None
    if record.get("image_sha256") != current:
        say(f"{scene}: the review record is for other image bytes than the selected image (image_sha256 differs)")
    attempt = selected.get("attempt")
    if attempt and record.get("receipt") != attempt:
        say(f"{scene}: the review record names receipt {record.get('receipt')!r}, not the selected {attempt}")
    reviewer = record.get("reviewer") if isinstance(record.get("reviewer"), dict) else {}
    session = str(reviewer.get("session") or "").strip()
    if not session:
        say(f"{scene}: the review record names no reviewer session")
    if reviewer.get("role") != "fresh-eyes":
        say(f"{scene}: the reviewer's role must be 'fresh-eyes' (a different session from the generator)")
    from_receipt = str((receipt or {}).get("generator_session") or "").strip()
    stated = str(record.get("generator_session") or "").strip()
    generator = from_receipt or stated
    if from_receipt and stated and stated != from_receipt:
        say(f"{scene}: the review record's generator_session differs from the receipt's")
    if not generator:
        say(f"{scene}: the generator session is unknown (no generator_session in the receipt or the record), "
            "so the review cannot be shown to be independent")
    elif session and session == generator:
        say(f"{scene}: reviewed by the generating session ({session}); a fresh-eyes reviewer must be "
            "another agent session")

    plan = plan_of(root, scene, register, attempt_checks(root, receipt))
    faces = {f.get("character"): f for f in record.get("faces") or [] if isinstance(f, dict)}
    for character in visible_in(register, scene):
        face = faces.get(character)
        if face is None:
            say(f"{scene}: no faces entry for {character}, who is visible")
            continue
        if face.get("face_visible") is False:
            if not str(face.get("note") or "").strip():
                say(f"{scene}: {character}'s face is marked not visible without a note (back view?)")
            continue
        observed = face.get("observed") if isinstance(face.get("observed"), dict) else {}
        empty = [field for field in FACE_FIELDS if not str(observed.get(field) or "").strip()]
        if empty:
            say(f"{scene}: {character}'s observed face lacks {', '.join(empty)}")
        if not isinstance(face.get("matches_plan"), bool):
            say(f"{scene}: {character}: matches_plan must be true or false (compare with the plan)")
        elif face["matches_plan"] is False and not overridden(record, f"faces:{character}"):
            say(f"{scene}: {character}'s face does not match the plan (planned "
                f"{face.get('planned') or (plan.get(character) or {}).get('emotion') or '?'}, observed "
                + ", ".join(normal(observed.get(f)) for f in FACE_FIELDS if observed.get(f)) + ")")
        repeats = [s for s in face.get("same_as") or [] if isinstance(s, str) and s.strip()]
        if repeats and not overridden(record, f"faces:{character}"):
            say(f"{scene}: {character}'s face repeats {', '.join(repeats)} (reviewer)")
    hands = defaultdict(list)
    for entry in record.get("hands") or []:
        if isinstance(entry, dict):
            hands[entry.get("character")].append(entry)
    for character, data in plan.items():
        if data.get("hands") and not hands.get(character):
            say(f"{scene}: no hands entry for {character}, whose hands the spec puts to work")
    for character, entries in hands.items():
        for entry in entries:
            missing = [key for key in ("visible", "left_right_clear", "palm_side_consistent", "mirrored_copy")
                       if key not in entry]
            if entry.get("visible") and not isinstance(entry.get("fingers"), list):
                missing.append("fingers")
            if missing:
                say(f"{scene}: {character} hands entry lacks {', '.join(missing)}")
            verdict = entry.get("verdict")
            if verdict not in VERDICTS:
                say(f"{scene}: {character} hands verdict must be pass, fail or cannot_check")
            defects = hand_defects(entry)
            if (defects or verdict == "fail") and not overridden(record, f"hands:{character}"):
                say(f"{scene}: {character} hands fail ({', '.join(defects) or 'reviewer verdict fail'})")
            elif verdict == "cannot_check":
                warnings.append(f"{scene}: {character}'s hands cannot be checked")
    expected = check_lines(attempt_checks(root, receipt))
    given = {c.get("check"): c for c in record.get("checks") or [] if isinstance(c, dict)}
    for line in expected:
        item = given.get(line)
        verdict = (item or {}).get("verdict")
        short = line if len(line) <= 70 else line[:67] + "..."
        if verdict not in VERDICTS:
            say(f"{scene}: no verdict for the check '{short}'")
        elif verdict == "fail" and not overridden(record, line):
            say(f"{scene}: check failed: '{short}'")
        elif verdict == "cannot_check":
            warnings.append(f"{scene}: cannot check '{short}'")
    if record.get("verdict") not in ("pass", "fail"):
        say(f"{scene}: the record's verdict must be pass or fail")
    elif record["verdict"] == "fail" and not overridden(record, "verdict"):
        say(f"{scene}: the reviewer's verdict is fail")
    for item in record.get("overrides") or []:
        if not isinstance(item, dict) or item.get("by") != "owner" or not str(item.get("note") or "").strip():
            say(f"{scene}: an override needs \"by\": \"owner\" and a note with what the owner said")
    return problems, warnings


def repeated_faces(observed):
    """observed: {character: [(scene, (brows, gaze, mouth), record)]} -> problems."""
    problems = []
    for character, seen in sorted(observed.items()):
        groups = defaultdict(list)
        for scene, key, record in seen:
            groups[key].append((scene, record))
        for key, found in groups.items():
            count, total = len(found), len(seen)
            if count < REPEAT_MINIMUM or not (count > REPEAT_COUNT or count / total > REPEAT_SHARE):
                continue
            if any(overridden(record, f"faces:{character}:repeat") for _, record in found):
                continue
            problems.append(f"{character}: same face ({', '.join(key)}) in {count} of {total} scenes "
                            f"({', '.join(scene for scene, _ in found)}); vary the expression with the text")
    return problems


def audit(root, project, required=False):
    """The audit's `review` and `faces` sections for every selected scene image."""
    paths = project.get("artifacts") or {}
    try:
        primary = project_path(root, paths["manuscript"]).read_text(encoding="utf-8-sig")
        scenes = list(project.get("scene_order") or scene_ids(primary))
        chosen = selections(root, paths)
    except (OSError, ValueError, KeyError, TypeError) as error:
        message = f"cannot read the selections: {error}"
        return ({"status": "invalid", "problems": [message] if required else [],
                 "warnings": [] if required else [message]},
                {"status": "unchecked", "problems": [], "warnings": []})
    register = register_of(root, project)
    problems, warnings, reviewed, missing = [], [], [], []
    observed = defaultdict(list)
    if chosen is None:
        problems.append("no render inventory selects the illustrations, so no image review can be checked")
        chosen = {}
    for scene in scenes:
        selected = chosen.get(scene) or {}
        if not selected.get("image"):
            continue
        relative = record_path(selected)
        try:
            path = project_path(root, relative)
        except ValueError as error:
            problems.append(f"{scene}: {error}")
            continue
        record = read_json(path) if path.is_file() else None
        if record is None:
            missing.append(scene)
            problems.append(f"{scene}: selected image has no review record ({relative})"
                            if not path.is_file() else f"{scene}: {relative} is not a JSON object")
            continue
        receipt = None
        if selected.get("attempt"):
            try:
                receipt = read_json(project_path(root, selected["attempt"]))
            except ValueError:
                receipt = None
        found, notes = record_problems(root, scene, selected, register, record, receipt)
        problems += found
        warnings += notes
        reviewed.append(scene)
        for face in record.get("faces") or []:
            if not isinstance(face, dict) or face.get("face_visible") is False:
                continue
            look = face.get("observed") if isinstance(face.get("observed"), dict) else {}
            key = tuple(normal(look.get(field)) for field in ("brows", "gaze", "mouth"))
            if all(key) and face.get("character"):
                observed[face["character"]].append((scene, key, record))
    repeats = repeated_faces(observed)
    review = {
        "status": "checked" if reviewed and not missing else "missing" if not reviewed else "partial",
        "reviewed": reviewed,
        "missing": missing,
        "problems": problems if required else [],
        "warnings": warnings + ([] if required else problems),
    }
    faces = {
        "status": "checked" if observed else "unchecked",
        "characters": {c: len(v) for c, v in sorted(observed.items())},
        "problems": repeats if required else [],
        "warnings": [] if required else repeats,
    }
    return review, faces


def target(root, project, scene, receipt_pointer):
    """(selected-like dict, receipt) for the scene's selected image or a named receipt."""
    if receipt_pointer:
        receipt = read_json(project_path(root, receipt_pointer))
        if receipt is None or receipt.get("status") != "succeeded":
            raise ValueError(f"{receipt_pointer} is not a succeeded receipt")
        image = (receipt.get("result") or {}).get("path")
        return {"image": image, "attempt": receipt_pointer}, receipt
    chosen = selections(root, project.get("artifacts") or {}) or {}
    selected = chosen.get(scene) or {}
    if not selected.get("image"):
        raise ValueError(f"{scene} has no selected image; name a candidate with --receipt")
    receipt = read_json(project_path(root, selected["attempt"])) if selected.get("attempt") else None
    return selected, receipt


def start(root, project, scene, session, agent, receipt_pointer):
    selected, receipt = target(root, project, scene, receipt_pointer)
    generator = str((receipt or {}).get("generator_session") or "").strip()
    if generator and generator == session:
        raise ValueError(f"session {session} generated this image; the fresh-eyes review must run in "
                         "another agent session")
    path = project_path(root, record_path(selected))
    if path.exists():
        raise ValueError(f"{path.relative_to(root).as_posix()} exists; review a new attempt or edit that record")
    register = register_of(root, project)
    plan = plan_of(root, scene, register, attempt_checks(root, receipt))
    record = {
        "schema_version": SCHEMA_VERSION,
        "scene": scene,
        "receipt": selected.get("attempt"),
        "image": selected["image"],
        "image_sha256": digest(project_path(root, selected["image"])),
        "reviewer": {"agent": agent, "session": session, "role": "fresh-eyes"},
        "generator_session": generator or None,
        "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "stage": "blind",
        "faces": [
            {"character": c, "observed": {field: "" for field in FACE_FIELDS}, "same_as": []}
            for c in visible_in(register, scene)
        ],
        "hands": [
            {"character": c, "visible": None, "fingers": [], "left_right_clear": None,
             "palm_side_consistent": None, "mirrored_copy": None, "verdict": None, "note": ""}
            for c, data in plan.items() if data.get("hands")
        ],
        "checks": [],
        "verdict": None,
        "overrides": [],
    }
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path.relative_to(root).as_posix(), record


def compare(root, project, scene, receipt_pointer):
    selected, receipt = target(root, project, scene, receipt_pointer)
    path = project_path(root, record_path(selected))
    record = read_json(path)
    if record is None:
        raise ValueError(f"no review record {path.relative_to(root).as_posix()}: run start first")
    blank = []
    for face in record.get("faces") or []:
        observed = face.get("observed") or {}
        if face.get("face_visible") is not False and any(not str(observed.get(f) or "").strip()
                                                         for f in FACE_FIELDS):
            blank.append(f"{face.get('character')}'s face")
    for entry in record.get("hands") or []:
        if entry.get("visible") is None or entry.get("mirrored_copy") is None:
            blank.append(f"{entry.get('character')}'s hands")
    if blank:
        raise ValueError("describe what the image shows first (blind pass): " + ", ".join(blank))
    plan = plan_of(root, scene, register_of(root, project), attempt_checks(root, receipt))
    for face in record.get("faces") or []:
        face.setdefault("planned", (plan.get(face.get("character")) or {}).get("emotion"))
        face.setdefault("matches_plan", None)
    known = {c.get("check") for c in record.get("checks") or [] if isinstance(c, dict)}
    record["checks"] = list(record.get("checks") or []) + [
        {"check": line, "verdict": None, "observation": ""}
        for line in check_lines(attempt_checks(root, receipt)) if line not in known
    ]
    record["stage"] = "compared"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path.relative_to(root).as_posix(), record


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    begin = sub.add_parser("start", help="write the blind review record of a scene image")
    begin.add_argument("book", type=Path)
    begin.add_argument("scene")
    begin.add_argument("--session", required=True, help="the reviewer's agent session (not the generator's)")
    begin.add_argument("--agent", default="agent", help="the reviewing agent, for example claude-code or codex")
    begin.add_argument("--receipt", help="review this candidate receipt instead of the selected image")
    plan = sub.add_parser("compare", help="add the plan and the checks once the blind pass is written")
    plan.add_argument("book", type=Path)
    plan.add_argument("scene")
    plan.add_argument("--receipt")
    check = sub.add_parser("check", help="exit 1 unless every selected scene image has a passing record")
    check.add_argument("book", type=Path)
    check.add_argument("--scene", nargs="+", help="only these scenes")
    check.add_argument("--quiet", "-q", action="store_true", help="one line per problem instead of JSON")
    args = parser.parse_args()
    root = args.book.resolve()
    try:
        project = read_project(root)
        if args.command == "start":
            if not args.session.strip():
                raise ValueError("--session must not be empty")
            path, record = start(root, project, args.scene, args.session.strip(), args.agent, args.receipt)
            print(json.dumps({"record": path, **record}, indent=2, ensure_ascii=False))
            return
        if args.command == "compare":
            path, record = compare(root, project, args.scene, args.receipt)
            print(json.dumps({"record": path, **record}, indent=2, ensure_ascii=False))
            return
        review, faces = audit(root, project, True)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"review_record: {error}\n")
    problems = [("review", p) for p in review["problems"]] + [("faces", p) for p in faces["problems"]]
    if args.scene:
        problems = [(s, p) for s, p in problems if s == "faces" or p.split(":", 1)[0] in args.scene]
    if args.quiet:
        print(f"review {'failed' if problems else 'passed'}: {len(problems)} problem{'s' * (len(problems) != 1)}")
        for section, problem in problems:
            print(f"{section}: {problem}")
    else:
        print(json.dumps({"review": review, "faces": faces}, indent=2, ensure_ascii=False))
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
