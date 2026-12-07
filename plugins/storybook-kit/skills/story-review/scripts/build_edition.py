#!/usr/bin/env python3
"""Build a self-contained HTML edition from the active scene-based manuscript."""

import argparse
import base64
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

from project_files import project_path, read_project

SCENE = re.compile(r"^## (S[0-9]+) \| (.+?) \| (.+)$", re.MULTILINE)
LINK = re.compile(r"\[([^\[\]\n]+)\]\(([^()\s]+)\)")
IMAGE_TYPES = {".jpeg": "jpeg", ".jpg": "jpeg", ".png": "png", ".webp": "webp"}


def reader_text(text, manuscript, root):
    def replace(match):
        if match.start() and text[match.start() - 1] == "!":
            return match[0]
        link = urlsplit(match[2])
        if link.scheme or link.netloc or not link.path or link.path.startswith("/"):
            return match[0]
        target = (manuscript.parent / unquote(link.path)).resolve()
        if target.is_relative_to(root / "characters") and target.suffix == ".md":
            return match[1]
        return match[0]

    return LINK.sub(replace, text)


def scene_images(root, paths):
    if "render_inventory" not in paths:
        return None
    inventory = json.loads(
        project_path(root, paths["render_inventory"]).read_text(encoding="utf-8")
    )
    if inventory["schema_version"] != 1:
        raise ValueError("Unsupported render inventory schema")
    selected = {}
    for asset in inventory["assets"]:
        if asset["kind"] != "scene":
            continue
        key = asset["id"].upper()
        if key in selected:
            raise ValueError(f"Duplicate scene render: {key}")
        selected[key] = (asset.get("selected") or {}).get("image")
    return selected


def illustration(root, scene, alt, selected, preview):
    image = selected.get(scene) if selected is not None else f"scenes/{scene}.jpg"
    path = project_path(root, image) if image else None
    if path is None or not path.is_file():
        if preview:
            return ""
        raise ValueError(f"{scene}: no selected illustration")
    media = IMAGE_TYPES.get(path.suffix.lower())
    if not media:
        raise ValueError(f"{scene}: unsupported image format {path.suffix}")
    content = path.read_bytes()
    if not content:
        raise ValueError(f"{scene}: empty image")
    payload = base64.b64encode(content).decode("ascii")
    return (
        f'<figure data-scene="{scene}"><img '
        f'src="data:image/{media};base64,{payload}" alt="{escape(alt)}"></figure>'
    )


def build(project_dir, preview=False):
    root = project_dir.resolve()
    project = read_project(root)
    paths = project["artifacts"]
    manuscript = project_path(root, paths["manuscript"])
    source = reader_text(manuscript.read_text(encoding="utf-8-sig"), manuscript, root)
    selected = scene_images(root, paths)
    intro, *scenes = SCENE.split(source)
    if not scenes:
        raise ValueError(
            "Expected scene headings in the form '## S01 | Title | Image description'"
        )
    first, separator, credit = intro.strip().partition("\n")
    title = first.removeprefix("# ") if first.startswith("# ") else project["title"]
    if not first.startswith("# "):
        credit = first + separator + credit
    navigation = []
    reading = []
    seen = set()
    for index in range(0, len(scenes), 4):
        scene, heading, alt, body = scenes[index : index + 4]
        if scene in seen:
            raise ValueError(f"Duplicate scene heading: {scene}")
        seen.add(scene)
        navigation.append(f'<li><a href="#{scene}">{escape(heading)}</a></li>')
        paragraphs = "\n".join(
            f"<p>{escape(paragraph)}</p>"
            for paragraph in re.split(r"\n[ \t]*\n+", body.strip())
            if paragraph.strip()
        )
        figure = illustration(root, scene, alt, selected, preview)
        reading.append(
            f'<section id="{scene}"><h2>{escape(heading)}</h2>{paragraphs}{figure}</section>'
        )
    fields = {
        "title": escape(title),
        "credit": escape(credit.strip()),
        "navigation": "\n".join(navigation),
        "reading": "\n".join(reading),
    }
    template = root / "reader.html"
    if template.is_file():
        return (
            project_path(root, "reader.html")
            .read_text(encoding="utf-8")
            .format(**fields)
        )
    return (
        '<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f"<title>{fields['title']}</title><main><h1>{fields['title']}</h1>"
        f"<p>{fields['credit']}</p><nav><ol>{fields['navigation']}</ol></nav>"
        f"<article>{fields['reading']}</article></main></html>"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="directory with project.json")
    parser.add_argument(
        "--output", type=Path, required=True, help="new HTML export path"
    )
    parser.add_argument(
        "--preview", action="store_true", help="allow missing illustrations"
    )
    args = parser.parse_args()
    try:
        html = build(args.project, args.preview)
        with args.output.open("x", encoding="utf-8") as output:
            output.write(html)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not build the book: {error}\n")
    print(args.output)


if __name__ == "__main__":
    main()
