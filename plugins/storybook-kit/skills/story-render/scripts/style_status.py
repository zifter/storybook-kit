#!/usr/bin/env python3
"""Compare the active art-book style with the recorded inputs of selected images."""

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
from pathlib import Path, PurePosixPath


def project_path(root, relative):
    if not isinstance(relative, str) or not relative.strip() or "\\" in relative:
        raise ValueError(f"Expected a relative project path: {relative!r}")
    path = PurePosixPath(relative)
    candidate = (root / path).resolve()
    if path.is_absolute() or ".." in path.parts or not candidate.is_relative_to(root):
        raise ValueError(f"Path lies outside the project: {relative}")
    return candidate


def read_object(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"Expected a JSON object in {path}")
    return value


def style_version(value):
    if value is None:
        return None
    if not isinstance(value, dict) or any(
        not isinstance(value.get(key), str) or not value[key].strip()
        for key in ("id", "revision")
    ):
        raise ValueError("A style version requires an id and revision")
    return {"id": value["id"], "revision": value["revision"]}


def selected_style(root, board):
    version = board["version"]
    if (
        not isinstance(version, str)
        or not version
        or not all(part.isascii() and part.isalnum() for part in version.split("-"))
    ):
        raise ValueError("Invalid art-book version")
    review_path = project_path(root, f"artbook/reviews/{version}.json")
    selected = board.get("selected_style")
    if review_path.exists():
        review = read_object(review_path)
        if review["board_version"] != version:
            raise ValueError("The review does not belong to this art-book version")
        selected = review["selected_style"]
    if selected is None:
        return None
    styles = [
        item
        for item in board["items"]
        if item["kind"] == "style" and item["id"] == selected
    ]
    if len(styles) != 1:
        raise ValueError(f"Expected exactly one style option with id {selected!r}")
    return style_version({"id": selected, "revision": styles[0].get("revision")})


FORMAT_SUFFIXES = {"png": ".png", "jpeg": ".jpg", "webp": ".webp"}


def image_format(path):
    """'png', 'jpeg' or 'webp' from the file's first bytes (not its name), or None."""
    with path.open("rb") as stream:
        header = stream.read(12)
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8"):
        return "jpeg"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    return None


def has_image_container(path):
    """True when the file is a complete PNG, JPEG or WebP, whatever its suffix says.

    A file with another suffix (not an image the Kit writes) is not checked."""
    if path.stat().st_size < 12:
        return False
    kind = image_format(path)
    if kind is None:
        return path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp")
    with path.open("rb") as stream:
        if kind == "jpeg":
            # Some encoders pad after the end marker; accept it within the last bytes.
            tail_start = max(0, path.stat().st_size - 64)
            stream.seek(tail_start)
            return b"\xff\xd9" in stream.read()
        if kind == "png":
            stream.seek(-12, 2)
            return stream.read(12)[4:8] == b"IEND"
        stream.seek(4)
        return int.from_bytes(stream.read(4), "little") + 8 == path.stat().st_size


def compare_style(root, target, render):
    if render is None:
        return None, "missing_image", "unknown"
    image = project_path(root, render["image"])
    attempt = render.get("attempt")
    recorded = render.get("style_used")
    provenance = "unknown"
    if attempt is not None:
        if recorded is not None:
            raise ValueError(
                "Use attempt provenance or an inline legacy style, not both"
            )
        receipt = read_object(project_path(root, attempt))
        recorded = receipt["style_used"]
        if receipt.get("fingerprint") and "inputs" in receipt:
            provenance = "recorded"
    used = style_version(recorded)
    if not image.is_file():
        return used, "missing_image", provenance
    if not has_image_container(image):
        return used, "damaged_image", provenance
    if target is None:
        return used, "awaiting_style", provenance
    if used is None:
        return used, "unknown_style", provenance
    return used, ("current" if used == target else "style_changed"), provenance


def style_status(root):
    root = root.resolve()
    project = read_object(root / "project.json")
    if type(project.get("schema_version")) is not int or project["schema_version"] != 1:
        raise ValueError("Unsupported project schema")
    artifacts = project["artifacts"]
    missing = [
        key for key in ("artbook_board", "render_inventory") if key not in artifacts
    ]
    if missing:
        return {
            "project": project["id"],
            "status": "incomplete",
            "missing_artifacts": missing,
            "assets": [],
        }
    board = read_object(project_path(root, artifacts["artbook_board"]))
    inventory = read_object(project_path(root, artifacts["render_inventory"]))
    if inventory["schema_version"] != 1:
        raise ValueError("Unsupported render inventory schema")
    target = selected_style(root, board)
    records = []
    selected_images = {}
    for asset in inventory["assets"]:
        if asset["id"] in selected_images:
            raise ValueError(f"Duplicate render ID: {asset['id']}")
        render = asset.get("selected")
        selected_images[asset["id"]] = render["image"] if render else None
        used, status, provenance = compare_style(root, target, render)
        records.append(
            {
                "id": asset["id"],
                "kind": asset["kind"],
                "image": render["image"] if render else None,
                "style_used": used,
                "input_provenance": provenance,
                "status": status,
            }
        )
    untracked = [
        item["id"]
        for item in board["items"]
        if item["kind"] in {"character", "scene"}
        and selected_images.get(item.get("render_id", item["id"])) != item["image"]
    ]
    return {
        "untracked_board_items": untracked,
        "project": project["id"],
        "board_version": board["version"],
        "selected_style": target,
        "assets": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="directory with project.json")
    args = parser.parse_args()
    try:
        report = style_status(args.project)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not check the project: {error}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
