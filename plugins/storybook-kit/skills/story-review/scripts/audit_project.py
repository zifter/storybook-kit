#!/usr/bin/env python3
"""Audit a book's character links, interaction evidence, and exact image copies."""

import argparse
import base64
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from project_files import project_path, read_project

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-render/scripts"))
import world_state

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
    return {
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="directory with project.json")
    parser.add_argument(
        "--require-references",
        action="store_true",
        help="fail unless the graph was checked and every visible state has a reference",
    )
    args = parser.parse_args()
    root = args.project.resolve()
    try:
        project = read_project(root)
        report = {
            "graph": audit_graph(
                root, project["artifacts"], project.get("scene_order")
            ),
            "world": audit_world(root, project),
            "images": audit_images(root),
        }
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not audit the project: {error}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    graph = report["graph"]
    if (
        report["world"].get("problems")
        or graph.get("problems")
        or (
            args.require_references
            and (graph["status"] != "checked" or graph["visible_without_reference"])
        )
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
