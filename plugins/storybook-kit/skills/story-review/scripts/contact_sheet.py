#!/usr/bin/env python3
"""Tile scene images in reading order into JPEG sheets for a visual review.

By default it uses the selected images from the render inventory. With
--candidates it uses the newest succeeded attempt of each scene instead, so a
fresh batch can be checked before anything is selected. Each sheet holds
--per-sheet tiles (four is readable at review size); every tile is labelled
with its scene ID. Requires Pillow.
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

from project_files import project_path, read_project

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-render/scripts"))
import world_state

RECEIPT = re.compile(r"v([0-9]+)\.json$")


def order(root, project):
    paths = project["artifacts"]
    source = project_path(root, paths["manuscript"]).read_text(encoding="utf-8")
    scenes = world_state.scene_order(project, source)
    if not scenes and "characters" in paths:
        register = json.loads(
            project_path(root, paths["characters"]).read_text(encoding="utf-8")
        )
        scenes = list(register["scenes"])
    return scenes


def selected_images(root, project):
    inventory = json.loads(
        project_path(root, project["artifacts"]["render_inventory"]).read_text(
            encoding="utf-8"
        )
    )
    return {
        asset["id"].upper(): asset["selected"]["image"]
        for asset in inventory["assets"]
        if asset["kind"] == "scene" and asset.get("selected", {}).get("image")
    }


def candidate_images(root, scenes):
    found = {}
    for scene in scenes:
        folder = root / "renders" / scene.lower() / "attempts"
        receipts = sorted(
            (int(m[1]), p)
            for p in folder.glob("v*.json")
            if (m := RECEIPT.search(p.name))
        )
        for _, path in reversed(receipts):
            receipt = json.loads(path.read_text(encoding="utf-8"))
            if receipt.get("status") == "succeeded" and receipt.get("result"):
                found[scene] = receipt["result"]["path"]
                break
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="first sheet path; more get -2, -3 suffixes",
    )
    parser.add_argument(
        "--candidates",
        action="store_true",
        help="newest succeeded attempts instead of selections",
    )
    parser.add_argument("--scenes", nargs="*", help="limit to these scene IDs")
    parser.add_argument("--per-sheet", type=int, default=4)
    parser.add_argument("--tile-width", type=int, default=768)
    args = parser.parse_args()
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        parser.exit(1, "contact_sheet.py needs Pillow: python3 -m pip install pillow\n")
    root = args.project.resolve()
    try:
        project = read_project(root)
        scenes = args.scenes or order(root, project)
        images = (
            candidate_images(root, scenes)
            if args.candidates
            else selected_images(root, project)
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not collect images: {error}\n")
    tiles = [
        (scene, project_path(root, images[scene]))
        for scene in scenes
        if scene in images
    ]
    missing = [scene for scene in scenes if scene not in images]
    if not tiles:
        parser.exit(1, "No images to tile\n")
    columns = 2 if args.per_sheet > 1 else 1
    width = args.tile_width
    sheets = []
    for start in range(0, len(tiles), args.per_sheet):
        group = tiles[start : start + args.per_sheet]
        thumbs = []
        for scene, path in group:
            image = Image.open(path).convert("RGB")
            image = image.resize((width, round(image.height * width / image.width)))
            thumbs.append((scene, image))
        height = max(image.height for _, image in thumbs)
        rows = -(-len(thumbs) // columns)
        sheet = Image.new(
            "RGB",
            (columns * width + (columns + 1) * 8, rows * (height + 8) + 8),
            "white",
        )
        draw = ImageDraw.Draw(sheet)
        for index, (scene, image) in enumerate(thumbs):
            x = 8 + (index % columns) * (width + 8)
            y = 8 + (index // columns) * (height + 8)
            sheet.paste(image, (x, y))
            draw.rectangle((x, y, x + 52, y + 22), fill="black")
            draw.text((x + 6, y + 5), scene, fill="white")
        output = (
            args.output
            if not sheets
            else args.output.with_name(
                f"{args.output.stem}-{len(sheets) + 1}{args.output.suffix}"
            )
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(output, quality=85)
        sheets.append({"path": str(output), "scenes": [scene for scene, _ in group]})
    print(json.dumps({"sheets": sheets, "missing": missing}, indent=2))


if __name__ == "__main__":
    main()
