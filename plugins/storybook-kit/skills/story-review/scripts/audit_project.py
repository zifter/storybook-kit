#!/usr/bin/env python3
"""Audit a book's character links, interaction evidence, catalog fields, translations, manuscript approval, character emotions in the scene specs, the fresh-eyes review of every selected image, and exact image copies.

--release is the one release check that every stage uses before a deliverable is
built: current approvals in every language, the catalog, the scene emotions, a passing
fresh-eyes review record of every selected image with no face repeated across scenes,
scenes aligned in every language, a verified illustration for every scene, current
built editions and a book folder that Studio and the website can read."""

import sys

# Python version guard: stop with a clear message instead of a traceback.
if sys.version_info < (3, 11):
    sys.exit(
        f"{__file__.replace(chr(92), '/').rsplit('/', 1)[-1]}: Storybook Kit needs Python 3.11 or newer; "
        f"this is Python {sys.version.split()[0]} ({sys.executable}). Run it with a newer python3, "
        "for example /opt/homebrew/bin/python3 or 'uv run --python 3.11 python <script>'."
    )

import argparse
import base64
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from edition_assets import image_problem, scene_assets
from project_files import LANGUAGE, project_path, read_project, scene_ids
import review_record

SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILLS / "story-render/scripts"))
import board_schema
import expressions
import world_state

sys.path.insert(0, str(SKILLS / "story-approve/scripts"))
import approval

GENRES = SKILLS / "story-workflow/references/genres.json"
CATALOG_FIELDS = ("genre", "age", "language", "summary")
AGE = re.compile(r"(0|[1-9][0-9]?)(?:\+|-(0|[1-9][0-9]?))")
MARKUP = re.compile(r"<[A-Za-z!/][^>]*>|\*\*|__|\[[^\]]+\]\([^)]+\)|^#{1,6}\s|`")
SENTENCE_END = re.compile(r"[.!?\u2026]+[\"'\u00bb\u201d)\]]*(?=\s|$)")
COVER_TYPES = {".jpeg", ".jpg", ".png", ".webp"}

RASTER = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".webp"}
EMBEDDED_IMAGE = re.compile(
    rb"data:image/[a-z+0-9.-]+;base64,([A-Za-z0-9+/=]+)", re.IGNORECASE
)


def artifact(root, paths, name):
    return json.loads(project_path(root, paths[name]).read_text(encoding="utf-8"))


def audit_images(root):
    copies = defaultdict(list)
    embeds = defaultdict(list)
    raster_count = 0
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        suffix = path.suffix.lower()
        relative = path.relative_to(root).as_posix()
        if suffix in RASTER:
            with path.open("rb") as image:
                digest = hashlib.file_digest(image, "sha256").hexdigest()
            stat = path.stat()
            copies[digest].append((relative, stat.st_size, (stat.st_dev, stat.st_ino)))
            raster_count += 1
        elif suffix == ".html":
            for match in EMBEDDED_IMAGE.finditer(path.read_bytes()):
                digest = hashlib.sha256(base64.b64decode(match[1])).hexdigest()
                embeds[digest].append(relative)
    duplicates = [
        {
            "paths": [path for path, _, _ in group],
            "extra_bytes": group[0][1] * (len(inodes) - 1),
        }
        for group in copies.values()
        if len(inodes := {inode for _, _, inode in group}) > 1
    ]
    return {
        "raster_files": raster_count,
        "distinct_raster_contents": len(copies),
        "duplicate_files": duplicates,
        "extra_bytes": sum(item["extra_bytes"] for item in duplicates),
        "embedded_image_instances": sum(map(len, embeds.values())),
        "repeated_export_images": sum(len(set(paths)) > 1 for paths in embeds.values()),
    }


def genre_ids():
    vocabulary = json.loads(GENRES.read_text(encoding="utf-8"))
    return {genre["id"] for genre in vocabulary["genres"]}


def catalog_problem(field, value):
    if not isinstance(value, str):
        return f"{field} must be a string"
    if field == "genre":
        if value not in genre_ids():
            return f"genre {value!r} is not in the genre vocabulary"
    elif field == "age":
        match = AGE.fullmatch(value)
        if not match or int(match[1]) > 18 or (
            match[2] is not None and not int(match[1]) < int(match[2]) <= 18
        ):
            return f"age {value!r} must be 'N+' or 'N-M' with 0 <= N < M <= 18"
    elif field == "language":
        if not LANGUAGE.fullmatch(value):
            return (
                f"language {value!r} must be a BCP 47 tag in canonical case, "
                "such as 'ru', 'en-GB' or 'sr-Latn-RS'"
            )
    elif field == "summary":
        text = value.strip()
        ends = [match.end() for match in SENTENCE_END.finditer(text)]
        sentences = len(ends) + (bool(text) and (not ends or ends[-1] < len(text)))
        if not text or "\n" in value or "\r" in value:
            return "summary must be one nonempty paragraph"
        if MARKUP.search(text):
            return "summary must be plain text, without HTML or Markdown"
        if len(text) > 400:
            return f"summary has {len(text)} characters; the limit is 400"
        if sentences > 3:
            return f"summary has {sentences} sentences; the limit is 3"
    return None


def cover_problem(root, cover):
    if not isinstance(cover, str):
        return "artifacts.cover must be a path"
    try:
        path = project_path(root, cover)
    except ValueError as error:
        return f"artifacts.cover: {error}"
    if path.suffix.lower() not in COVER_TYPES:
        return f"artifacts.cover {cover!r} must be a .jpg, .png or .webp image"
    if not path.is_file():
        return f"artifacts.cover {cover!r} does not exist"
    return image_problem(path.read_bytes(), f"artifacts.cover {cover!r}")


def audit_catalog(root, project, required=False):
    present = [field for field in CATALOG_FIELDS if field in project]
    problems = []
    missing = []
    for field in CATALOG_FIELDS:
        if field not in project:
            missing.append(field)
        elif problem := catalog_problem(field, project[field]):
            problems.append(problem)
    cover = project["artifacts"].get("cover")
    if cover is None:
        missing.append("cover")
    elif problem := cover_problem(root, cover):
        problems.append(problem)
    if required:
        problems.extend(f"missing catalog field: {field}" for field in missing)
    return {
        "status": "invalid"
        if problems
        else "missing"
        if not present
        else "partial"
        if len(present) < len(CATALOG_FIELDS)
        else "checked",
        "fields": present,
        "missing": missing,
        "problems": problems,
    }


def audit_graph(root, paths, planned_scenes=None):
    if "characters" not in paths:
        return {"status": "missing_register"}

    register = artifact(root, paths, "characters")
    if register["schema_version"] != 1:
        raise ValueError("Unsupported character register schema")
    board = (
        artifact(root, paths, "artbook_board")
        if "artbook_board" in paths
        else {"items": []}
    )
    schema = [f"board: {p}" for p in board_schema.board_problems(board)] if "artbook_board" in paths else []
    schema += [f"register: {p}" for p in board_schema.register_problems(
        register, board if "artbook_board" in paths else None)]
    items = {item["id"]: item for item in board["items"] if item["kind"] == "character"}
    source = project_path(root, register["source_manuscript"]).read_text(
        encoding="utf-8"
    )
    paragraphs = []
    scene_order = []
    current_scene = None
    source_scenes = re.findall(r"^#{1,6}[ \t]+(S[0-9]+)\b", source, re.MULTILINE)
    for part in re.split(r"\n[ \t]*\n|\n(?=#{1,6}[ \t]+)", source):
        if heading := re.match(r"^#{1,6}[ \t]+(S[0-9]+)\b", part):
            current_scene = heading[1]
        if part.strip() and not part.lstrip().startswith("#"):
            paragraphs.append(part.lstrip("\n"))
            scene_order.append(current_scene)
    problems = []
    if register["manuscript"] != paths.get("manuscript"):
        problems.append("Character register points to a different manuscript revision")
    if len(set(source_scenes)) != len(source_scenes):
        problems.append("Duplicate scene IDs in the source manuscript")
    if planned_scenes is not None:
        if (
            not isinstance(planned_scenes, list)
            or not planned_scenes
            or any(
                not isinstance(scene, str)
                or not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", scene)
                for scene in planned_scenes
            )
        ):
            raise ValueError("project.scene_order must be a nonempty list of scene IDs")
        if len(set(planned_scenes)) != len(planned_scenes):
            problems.append("Duplicate scene IDs in project.scene_order")
        if source_scenes and planned_scenes != source_scenes:
            problems.append(
                "project.scene_order does not match manuscript scene headings"
            )
    expected = set(planned_scenes if planned_scenes is not None else source_scenes)
    cast = {}
    ready = 0
    mirrored = 0
    for character in register["characters"]:
        key = character["id"]
        states = {state["id"]: state for state in character["states"]}
        if key in cast or len(states) != len(character["states"]):
            problems.append(f"Duplicate character or state ID: {key}")
        cast[key] = states
        for anchor in character.get("anchors", []):
            paragraph, start, quote = (
                anchor["paragraph"],
                anchor["start"],
                anchor["exact"],
            )
            if not (
                1 <= paragraph <= len(paragraphs)
                and start >= 0
                and quote
                and paragraphs[paragraph - 1].startswith(quote, start)
            ):
                problems.append(
                    f"{key}: stale anchor at paragraph {paragraph}, offset {start}"
                )
            if anchor["state"] not in states:
                problems.append(f"{key}: unknown anchor state {anchor['state']}")
        for state_id, state in states.items():
            card = project_path(root, f"characters/{key}/{state_id}.md")
            description = character.get("description")
            if (
                card.is_file()
                and description
                and description in card.read_text(encoding="utf-8")
            ):
                mirrored += 1
            if (reference := state.get("reference_item")) is None:
                continue
            item = items.get(reference)
            if item and project_path(root, item["image"]).is_file():
                ready += 1
            else:
                problems.append(
                    f"{key}/{state_id}: missing art-book reference {reference}"
                )

    def check(scene, endpoint):
        character, state = endpoint["character"], endpoint["state"]
        if state not in cast.get(character, {}):
            problems.append(f"{scene}: unknown character/state {character}/{state}")

    interactions = 0
    unreviewed_scenes = []
    scenes = register.get("scenes", {})
    if expected:
        for missing in sorted(expected - scenes.keys()):
            problems.append(f"Missing scene in character register: {missing}")
        for extra in sorted(scenes.keys() - expected):
            problems.append(f"Unexpected scene in character register: {extra}")
    elif not scenes:
        problems.append("Character register contains no scenes")
    visible_without_reference = set()
    for scene, data in scenes.items():
        for key in ("visible", "mentioned"):
            for endpoint in data.get(key, []):
                check(scene, endpoint)
                if key == "visible":
                    character, state = endpoint["character"], endpoint["state"]
                    reference = (
                        cast.get(character, {}).get(state, {}).get("reference_item")
                    )
                    if reference is None or reference not in items:
                        visible_without_reference.add((scene, character, state))
        for event in data.get("changes", []):
            for key in ("from", "to"):
                check(scene, {"character": event["character"], "state": event[key]})
        if "interactions" not in data:
            unreviewed_scenes.append(scene)
        for edge in data.get("interactions", []):
            interactions += 1
            check(scene, edge["from"])
            check(scene, edge["to"])
            if edge["from"]["character"] == edge["to"]["character"]:
                problems.append(
                    f"{scene}: interaction endpoints must be distinct characters"
                )
            evidence = edge["evidence"]
            paragraph, start, quote = (
                evidence["paragraph"],
                evidence["start"],
                evidence["exact"],
            )
            if not edge["kind"] or not (
                1 <= paragraph <= len(paragraphs)
                and start >= 0
                and quote
                and paragraphs[paragraph - 1].startswith(quote, start)
                and scene_order[paragraph - 1] in (None, scene)
            ):
                problems.append(
                    f"{scene}: missing relation or invalid interaction evidence at {paragraph}:{start}"
                )
    broken_links = []
    current = project_path(root, paths["manuscript"]) if isinstance(paths.get("manuscript"), str) else None
    if current is not None and current.is_file():
        for number, line in enumerate(current.read_text(encoding="utf-8").splitlines(), 1):
            for target in re.findall(r"\]\(([^()\s]+\.md)\)", line):
                resolved = (current.parent / target).resolve()
                if resolved.is_relative_to(root / "characters") and not resolved.is_file():
                    broken_links.append(f"line {number}: {target}")
    scenes_without_cast = sorted(
        scene for scene, data in scenes.items()
        if not data.get("visible") and not data.get("mentioned") and not str(data.get("reason", "")).strip()
    )
    return {
        "schema_problems": schema,
        "broken_character_links": broken_links,
        "scenes_without_cast": scenes_without_cast,
        "status": "broken_links"
        if problems
        else "incomplete_interactions"
        if unreviewed_scenes
        else "unverified_scene_coverage"
        if not expected
        else "checked",
        "characters": len(cast),
        "states": sum(map(len, cast.values())),
        "scenes": len(scenes),
        "interactions": interactions,
        "scenes_without_interaction_review": unreviewed_scenes,
        "states_with_reference": ready,
        "visible_without_reference": [
            {"scene": scene, "character": character, "state": state}
            for scene, character, state in sorted(visible_without_reference)
        ],
        "cards_mirroring_character_description": mirrored,
        "problems": problems,
    }


def audit_translation(root, project, entry, primary_scenes, required):
    """Return (report, problems) for one translation entry."""
    language = entry.get("language")
    report = {"language": language}
    problems = []
    if not isinstance(entry.get("title"), str) or not entry["title"].strip():
        problems.append("title is missing")
    if "summary" in entry:
        if problem := catalog_problem("summary", entry["summary"]):
            problems.append(problem)
    elif required:
        problems.append("missing catalog field: summary")
    manuscript = entry.get("manuscript")
    if not isinstance(manuscript, str):
        problems.append("manuscript is missing")
        return report, problems
    try:
        source = project_path(root, manuscript).read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as error:
        problems.append(f"manuscript {manuscript!r}: {error}")
        return report, problems
    found = scene_ids(source)
    report["scenes"] = len(found)
    if found != primary_scenes:
        problems.append(
            f"scenes {' '.join(found) or '(none)'} differ from the primary scenes "
            f"{' '.join(primary_scenes) or '(none)'}"
        )
    paths = project["artifacts"]
    shared = {"artbook_board": paths["artbook_board"]} if "artbook_board" in paths else {}
    if "characters" in entry:
        graph = audit_graph(
            root,
            {"characters": entry["characters"], "manuscript": manuscript, **shared},
            project.get("scene_order"),
        )
        report["graph"] = graph["status"]
        problems.extend(graph["problems"])
    if "world" in entry:
        world = audit_world(
            root,
            {
                "artifacts": {"world": entry["world"], **shared},
                "scene_order": project.get("scene_order"),
            },
        )
        report["world"] = world.get("status")
        problems.extend(world.get("problems", []))
    if "edition" in entry:
        problems.extend(edition_link_problems(root, entry["edition"]))
    return report, problems


def edition_link_problems(root, pointer):
    """An edition JSON exists and the HTML and images it names exist beside it."""
    try:
        path = project_path(root, pointer)
    except (TypeError, ValueError) as error:
        return [f"edition: {error}"]
    if not path.is_file():
        return [f"edition {pointer!r} does not exist"]
    if path.suffix.lower() != ".json":
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"edition {pointer!r}: {error}"]
    if not isinstance(data, dict):
        return [f"edition {pointer!r} is not a JSON object"]
    problems = []
    folder = path.parent
    named = [data.get("html")] + [scene.get("image") for scene in data.get("scenes") or []
                                   if isinstance(scene, dict) and scene.get("image")]
    for name in named:
        if not isinstance(name, str) or not (folder / name).resolve().is_relative_to(root) \
                or not (folder / name).is_file():
            problems.append(f"edition {pointer!r} names a missing file {name!r}")
    return problems


def audit_translations(root, project, required=False):
    entries = project.get("translations")
    if entries is None:
        return {"status": "none", "languages": [], "problems": []}
    if not isinstance(entries, list) or not entries:
        return {
            "status": "invalid",
            "languages": [],
            "problems": ["translations must be a nonempty list of objects"],
        }
    primary = project.get("language")
    problems = []
    if not isinstance(primary, str) or not LANGUAGE.fullmatch(primary):
        problems.append("a translated book needs the primary language in project.json 'language' "
                        "(the first language of the confirmed brief)")
    else:
        brief = approval.brief_of(root, project)
        if brief and brief["status"] == "confirmed" and brief["languages"] and brief["languages"][0] != primary:
            problems.append(f"project.json language {primary!r} is not the brief's first language "
                            f"{brief['languages'][0]!r}")
    if project.get("scene_order"):
        primary_scenes = list(project["scene_order"])
    else:
        primary_scenes = scene_ids(
            project_path(root, project["artifacts"]["manuscript"]).read_text(
                encoding="utf-8-sig"
            )
        )
    seen = set()
    languages = []
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            problems.append(f"translation {index}: must be an object")
            continue
        language = entry.get("language")
        label = f"translation {language}" if isinstance(language, str) else f"translation {index}"
        if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
            problems.append(
                f"{label}: language {language!r} must be a BCP 47 tag in canonical case"
            )
        elif language == primary:
            problems.append(f"{label}: same language as the primary text")
        elif language in seen:
            problems.append(f"{label}: language is repeated")
        seen.add(language)
        try:
            report, found = audit_translation(
                root, project, entry, primary_scenes, required
            )
        except (OSError, ValueError, KeyError, TypeError) as error:
            report, found = {"language": language}, [f"cannot audit: {error}"]
        languages.append(report)
        problems.extend(f"{label}: {problem}" for problem in found)
    return {
        "status": "invalid" if problems else "checked",
        "languages": languages,
        "problems": problems,
    }


def audit_world(root, project):
    paths = project["artifacts"]
    if "world" not in paths:
        return {"status": "missing_register"}
    world = artifact(root, paths, "world")
    source = project_path(root, world["source_manuscript"]).read_text(encoding="utf-8")
    paragraphs, paragraph_scenes = world_state.manuscript_paragraphs(source)
    board = (
        artifact(root, paths, "artbook_board")
        if "artbook_board" in paths
        else {"items": []}
    )
    items = {
        item["id"]
        for item in board["items"]
        if project_path(root, item["image"]).is_file()
    }
    order = world_state.scene_order(project, source)
    report, _ = world_state.audit(world, order, paragraphs, paragraph_scenes, items)
    return report


SPEC_VERSION = re.compile(r"^spec-v([0-9]+)\.md$")
SPEC_SECTION = re.compile(r"^## +(.+?)\s*$", re.MULTILINE)
# "- Emotion: Lev — proud; chin up, fists on hips" in a spec's ## Must show.
EMOTION = expressions.EMOTION
# One expression family may fill at most 40% of a character's scene emotions (half of
# the book's) across four scenes or more, and at most three scenes in a row.
REPEATED_SHARE = 0.4
BOOK_SHARE = 0.5
REPEATED_MINIMUM = 4
REPEATED_RUN = 3


def latest_spec(root, scene):
    folder = root / "scenes" / scene
    found = [(int(m[1]), path) for path in folder.glob("spec-v*.md") if (m := SPEC_VERSION.match(path.name))]
    return max(found)[1] if found else None


def spec_bullets(text, title):
    parts = SPEC_SECTION.split(text)
    for heading, body in zip(parts[1::2], parts[2::2]):
        if heading.strip().lower() == title:
            return [line.strip()[2:].strip() for line in body.splitlines() if line.strip().startswith(("- ", "* "))]
    return []


def audit_emotions(root, project, required=False):
    """Every visible character in a scene spec has an emotion and body language, the
    default sheet expression is ruled out, and the book does not repeat one expression."""
    paths = project["artifacts"]
    if "characters" not in paths:
        return {"status": "missing_register"}
    register = artifact(root, paths, "characters")
    names = expressions.character_names(register)
    scenes, issues, missing_specs = {}, [], []
    known = register.get("scenes") or {}
    order = [s for s in project.get("scene_order") or [] if s in known] or sorted(known)
    for scene in order:
        entry = known[scene]
        visible = sorted({v.get("character") for v in entry.get("visible", []) if isinstance(v, dict)} - {None})
        if not visible:
            continue
        spec = latest_spec(root, scene)
        if spec is None:
            missing_specs.append(scene)
            continue
        text = spec.read_text(encoding="utf-8")
        found = {
            who: {"emotion": value["emotion"], "body": value["body"]}
            for who, value in expressions.emotion_lines(spec_bullets(text, "must show"), names).items()
        }
        scenes[scene] = found
        relative = spec.relative_to(root).as_posix()
        for character in visible:
            if character not in found:
                issues.append(f"{scene}: {relative} gives {character} no 'Emotion:' line in Must show")
            elif not found[character]["body"]:
                issues.append(f"{scene}: {character} has an emotion but no body language")
        avoid = spec_bullets(text, "must not show")
        for character in visible:
            if character in found and not expressions.rules_out_default(avoid, character, names):
                issues.append(f"{scene}: Must not show does not rule out the default sheet expression of "
                              f"{character} (one bullet naming {character} and the default or turnaround face)")
    repeated = []
    per_character = defaultdict(list)
    for scene, found in scenes.items():
        for character, value in found.items():
            per_character[character].append((scene, value["emotion"]))
    every = [item for values in per_character.values() for item in values]
    for who, values in sorted(per_character.items()) + [("the book", every)]:
        if len(values) < REPEATED_MINIMUM:
            continue
        groups = defaultdict(list)
        for scene, emotion in values:
            groups[expressions.family(emotion)].append(emotion)
        name, labels = max(groups.items(), key=lambda item: (len(item[1]), item[0]))
        share = BOOK_SHARE if who == "the book" else REPEATED_SHARE
        if len(labels) / len(values) > share:
            what = (f"'{labels[0]}'" if len(set(labels)) == 1
                    else f"one face '{name}' ({', '.join(sorted(set(labels)))})")
            repeated.append(f"{who}: {what} in {len(labels)} of {len(values)} scene emotions; vary the "
                            "expression with the text")
        if who == "the book":
            continue
        run = []
        for scene, emotion in values + [(None, None)]:
            if run and (emotion is None or expressions.family(emotion) != expressions.family(run[-1][1])):
                if len(run) > REPEATED_RUN:
                    repeated.append(f"{who}: one face '{expressions.family(run[0][1])}' in {len(run)} scenes "
                                    f"in a row ({run[0][0]}-{run[-1][0]}); vary the expression with the text")
                run = []
            if emotion is not None:
                run.append((scene, emotion))
    warnings = issues + list(dict.fromkeys(repeated))
    return {
        "status": "checked",
        "scenes": scenes,
        "missing_specs": missing_specs,
        "problems": warnings if required else [],
        "warnings": [] if required else warnings,
    }


def report_problems(report, require_references=False):
    """Every reason the audit fails, as (section, message) pairs in report order."""
    graph = report["graph"]
    problems = [
        (section, problem)
        for section in ("graph", "world", "catalog", "translations", "approval", "emotions", "review", "faces")
        for problem in report[section].get("problems", [])
    ]
    if require_references:
        problems.extend(("references", problem) for problem in graph.get("schema_problems", []))
        if graph["status"] != "checked":
            problems.append(
                ("references", f"character graph status is {graph['status']}, not checked")
            )
        problems.extend(
            (
                "references",
                f"{item['scene']}: {item['character']}/{item['state']} is visible "
                "without an art-book reference",
            )
            for item in graph.get("visible_without_reference", [])
        )
        problems.extend(
            ("references", f"manuscript links a missing character card at {link}")
            for link in graph.get("broken_character_links", [])
        )
        problems.extend(
            ("references", f"{scene}: no visible or mentioned character and no 'reason' in the register")
            for scene in graph.get("scenes_without_cast", [])
        )
        if report.get("world", {}).get("status") == "missing_register":
            problems.append(("references", "no world register (artifacts.world): places, props and time of day "
                                           "are not checked"))
    return problems


def audit_compatibility(root, project):
    """Things Studio and the website need beyond the schema: the book folder is named by
    the project ID, and the contact sheet linked for Studio is the HTML gallery."""
    problems = []
    if project.get("id") != root.name:
        problems.append(f"project id {project.get('id')!r} differs from the folder name {root.name!r}: "
                        "Studio and the website find the book by its folder")
    sheet = project["artifacts"].get("contact_sheet")
    if isinstance(sheet, str) and not sheet.lower().endswith(".html"):
        problems.append(f"artifacts.contact_sheet {sheet!r} must be the HTML gallery (review_html.py); "
                        "keep JPEG batch sheets (contact_sheet.py) out of the manifest")
    return {"status": "invalid" if problems else "checked", "problems": [], "warnings": problems}


def audit_release(root, project):
    """The release section: verified illustrations in reading order and current editions."""
    primary = project_path(root, project["artifacts"]["manuscript"]).read_text(encoding="utf-8-sig")
    scenes = list(project.get("scene_order") or scene_ids(primary))
    assets = scene_assets(root, project, scenes)
    problems = list(assets["problems"])
    texts = [(project.get("language"), project.get("artifacts", {}).get("edition"), project["artifacts"]["manuscript"])]
    texts += [(t.get("language"), t.get("edition"), t.get("manuscript"))
              for t in project.get("translations") or [] if isinstance(t, dict)]
    for language, edition, manuscript in texts:
        if not isinstance(edition, str) or not edition.endswith(".json") or not isinstance(manuscript, str):
            continue
        problems.extend(edition_link_problems(root, edition))
        try:
            data = json.loads(project_path(root, edition).read_text(encoding="utf-8"))
            current = approval.words_digest(project_path(root, manuscript))
        except (OSError, ValueError, TypeError):
            continue
        source = data.get("source") if isinstance(data, dict) else None
        label = language or "primary"
        if not isinstance(source, dict):
            problems.append(f"{label}: edition {edition} records no source; rebuild it from the approved text")
        elif source.get("text_sha256") != current:
            problems.append(f"{label}: edition {edition} was built from other words than {manuscript}; rebuild it")
    return {
        "verified_scenes": assets["verified"],
        "legacy_provenance": assets["legacy"],
        "problems": problems,
    }


def release_check(root):
    """Every reason the book is not ready to release, as (section, message) pairs."""
    project = read_project(root)
    review, faces = review_record.audit(root, project, True)
    report = {
        "graph": {"problems": []},
        "world": {"problems": []},
        "catalog": audit_catalog(root, project, True),
        "translations": audit_translations(root, project, True),
        "approval": approval.audit(root, project, True),
        "emotions": audit_emotions(root, project, True),
        "review": review,
        "faces": faces,
    }
    problems = report_problems(report)
    problems += [("release", p) for p in audit_release(root, project)["problems"]]
    problems += [("compatibility", p) for p in audit_compatibility(root, project)["warnings"]]
    return problems


def summary_lines(problems):
    """The --quiet output: one summary line, then one line per problem."""
    count = len(problems)
    status = "failed" if problems else "passed"
    noun = "problem" if count == 1 else "problems"
    return [f"audit {status}: {count} {noun}"] + [
        f"{section}: {message}" for section, message in problems
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="directory with project.json")
    parser.add_argument(
        "--require-references",
        action="store_true",
        help="fail unless the graph was checked and every visible state has a reference",
    )
    parser.add_argument(
        "--require-catalog",
        action="store_true",
        help="fail unless genre, age, language, summary and a raster cover are present "
        "and every translation has a summary",
    )
    parser.add_argument(
        "--require-approval",
        action="store_true",
        help="fail unless the manuscript and every translation are approved and unchanged "
        "since (manuscript_approval in project.json)",
    )
    parser.add_argument(
        "--require-emotions",
        action="store_true",
        help="fail unless every visible character in every scene spec has an emotion and body "
        "language and the book does not repeat one expression in most scenes",
    )
    parser.add_argument(
        "--require-review",
        action="store_true",
        help="fail unless every selected scene image has a passing fresh-eyes review record "
        "(vNN.review.json) from another session than the generator's, and no character shows "
        "the same observed face across scenes",
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="the release check: --require-approval, --require-catalog, --require-emotions and "
        "--require-review, plus a verified illustration for every scene, current editions and a "
        "folder named by the project ID",
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument(
        "--json",
        dest="quiet",
        action="store_false",
        help="print the full JSON report (the default)",
    )
    output.add_argument(
        "--quiet",
        "-q",
        dest="quiet",
        action="store_true",
        help="print one summary line ('audit passed: 0 problems' or "
        "'audit failed: N problems') and then one line per problem",
    )
    parser.set_defaults(quiet=False)
    args = parser.parse_args()
    if args.release:
        args.require_approval = args.require_catalog = True
        args.require_emotions = args.require_review = True
    root = args.project.resolve()
    try:
        project = read_project(root)
        report = {
            "graph": audit_graph(
                root, project["artifacts"], project.get("scene_order")
            ),
            "world": audit_world(root, project),
            "catalog": audit_catalog(root, project, args.require_catalog),
            "translations": audit_translations(root, project, args.require_catalog),
            "approval": approval.audit(root, project, args.require_approval),
            "emotions": audit_emotions(root, project, args.require_emotions),
            "images": audit_images(root),
            "compatibility": audit_compatibility(root, project),
        }
        report["review"], report["faces"] = review_record.audit(root, project, args.require_review)
        if args.release:
            report["release"] = audit_release(root, project)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not audit the project: {error}\n")
    problems = report_problems(report, args.require_references)
    if args.release:
        problems += [("release", p) for p in report["release"]["problems"]]
        problems += [("compatibility", p) for p in report["compatibility"]["warnings"]]
    if args.quiet:
        print("\n".join(summary_lines(problems)))
    else:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
