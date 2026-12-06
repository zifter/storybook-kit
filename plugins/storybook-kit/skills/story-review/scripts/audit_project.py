#!/usr/bin/env python3
"""Audit a book's character links, interaction evidence, and exact image copies."""

import argparse
import base64
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath

RASTER = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".webp"}
EMBEDDED_IMAGE = re.compile(
    rb"data:image/[a-z+0-9.-]+;base64,([A-Za-z0-9+/=]+)", re.IGNORECASE
)


def project_path(root, relative):
    path = PurePosixPath(relative)
    target = (root / path).resolve()
    if (
        path.is_absolute()
        or ".." in path.parts
        or "\\" in relative
        or not target.is_relative_to(root)
    ):
        raise ValueError(f"Path lies outside the book: {relative}")
    return target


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


def audit_graph(root, paths):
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
    for part in re.split(r"\n[ \t]*\n", source):
        if heading := re.match(r"^#{1,6}\s+(S[0-9]+)\b", part):
            current_scene = heading[1]
        if part.strip() and not part.lstrip().startswith("#"):
            paragraphs.append(part)
            scene_order.append(current_scene)
    problems = []
    if register["manuscript"] != paths.get("manuscript"):
        problems.append("Character register points to a different manuscript revision")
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
    for scene, data in scenes.items():
        for key in ("visible", "mentioned"):
            for endpoint in data.get(key, []):
                check(scene, endpoint)
        for event in data.get("changes", []):
            for key in ("from", "to"):
                check(scene, {"character": event["character"], "state": event[key]})
        if "interactions" not in data:
            unreviewed_scenes.append(scene)
        for edge in data.get("interactions", []):
            interactions += 1
            check(scene, edge["from"])
            check(scene, edge["to"])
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
        else "checked",
        "characters": len(cast),
        "states": sum(map(len, cast.values())),
        "scenes": len(scenes),
        "interactions": interactions,
        "scenes_without_interaction_review": unreviewed_scenes,
        "states_with_reference": ready,
        "cards_mirroring_character_description": mirrored,
        "problems": problems,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="directory with project.json")
    root = parser.parse_args().project.resolve()
    try:
        project = json.loads((root / "project.json").read_text(encoding="utf-8"))
        report = {
            "graph": audit_graph(root, project["artifacts"]),
            "images": audit_images(root),
        }
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not audit the project: {error}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["graph"].get("problems"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
