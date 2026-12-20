"""Image checks shared by the edition build and the audit.

An illustration or a cover is accepted only when its bytes are a PNG, JPEG or WebP
whose pixel size can be read. A selected scene image is `verified` when the render
inventory points at a succeeded receipt whose stored result has the same SHA-256,
`legacy` when the selection has no receipt (an older book, or a `style.json`
pointer), and a problem when the receipt is missing, did not succeed or names other
bytes.
"""

import hashlib
import json

from project_files import project_path

JPEG_FRAMES = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
EXTENSIONS = {"jpeg": ".jpg", "png": ".png", "webp": ".webp"}


def image_kind(data):
    """'png', 'jpeg' or 'webp' from the first bytes, or None."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8"):
        return "jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def jpeg_size(data):
    index = 2
    while index + 4 <= len(data):
        if data[index] != 0xFF:
            break
        marker = data[index + 1]
        if marker == 0xFF:
            index += 1
            continue
        if marker == 0x01 or 0xD0 <= marker <= 0xD8:
            index += 2
            continue
        length = int.from_bytes(data[index + 2 : index + 4], "big")
        if marker in JPEG_FRAMES and length >= 7 and index + 9 <= len(data):
            height = int.from_bytes(data[index + 5 : index + 7], "big")
            width = int.from_bytes(data[index + 7 : index + 9], "big")
            return width, height
        if marker == 0xDA or length < 2:
            break
        index += 2 + length
    return None


def webp_size(data):
    chunk = data[12:16]
    if chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a" and len(data) >= 30:
        width = int.from_bytes(data[26:28], "little") & 0x3FFF
        height = int.from_bytes(data[28:30], "little") & 0x3FFF
        return width, height
    if chunk == b"VP8L" and data[20:21] == b"\x2f" and len(data) >= 25:
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if chunk == b"VP8X" and len(data) >= 30:
        width = int.from_bytes(data[24:27], "little") + 1
        height = int.from_bytes(data[27:30], "little") + 1
        return width, height
    return None


def image_size(data, media):
    """Return (width, height) in pixels read from the image header, or None."""
    if media == "png":
        if data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR":
            size = (
                int.from_bytes(data[16:20], "big"),
                int.from_bytes(data[20:24], "big"),
            )
        else:
            size = None
    elif media == "jpeg":
        size = jpeg_size(data) if data.startswith(b"\xff\xd8") else None
    else:
        size = webp_size(data) if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None
    return size if size and all(size) else None


def image_problem(data, label):
    """None for a readable PNG, JPEG or WebP; otherwise what is wrong with it."""
    if not data:
        return f"{label} is empty"
    kind = image_kind(data)
    if kind is None:
        return f"{label} is not a PNG, JPEG or WebP image"
    if image_size(data, kind) is None:
        return f"{label}: cannot read the size of the {kind} image (truncated or damaged)"
    return None


def selections(root, paths):
    """{scene ID: the inventory's `selected` object} for scene assets, or None
    without an inventory."""
    if "render_inventory" not in paths:
        return None
    inventory = json.loads(project_path(root, paths["render_inventory"]).read_text(encoding="utf-8"))
    if inventory["schema_version"] != 1:
        raise ValueError("Unsupported render inventory schema")
    selected = {}
    for asset in inventory["assets"]:
        if asset["kind"] != "scene":
            continue
        key = asset["id"].upper()
        if key in selected:
            raise ValueError(f"Duplicate scene render: {key}")
        selected[key] = asset.get("selected") or {}
    return selected


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def provenance(root, scene, selected):
    """("verified" | "legacy", None) or (None, problem) for one selected image."""
    attempt = selected.get("attempt")
    if not attempt or not str(attempt).startswith("renders/") or not str(attempt).endswith(".json"):
        return "legacy", None
    try:
        path = project_path(root, attempt)
    except ValueError as error:
        return None, f"{scene}: selected attempt: {error}"
    if not path.is_file():
        return None, f"{scene}: the selected receipt {attempt} does not exist"
    try:
        receipt = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return None, f"{scene}: cannot read the selected receipt {attempt}: {error}"
    if not isinstance(receipt, dict) or receipt.get("status") != "succeeded":
        return None, f"{scene}: the selected receipt {attempt} did not succeed"
    result = receipt.get("result") or {}
    try:
        image = project_path(root, selected.get("image"))
    except (TypeError, ValueError) as error:
        return None, f"{scene}: selected image: {error}"
    if not image.is_file():
        return None, f"{scene}: the selected image {selected.get('image')} does not exist"
    if result.get("sha256") != digest(image):
        return None, f"{scene}: the selected image is not the result of {attempt} (its SHA-256 differs)"
    return "verified", None


def scene_assets(root, project, scenes):
    """Check the selected illustration of every scene in reading order.

    Returns {"verified": [...], "legacy": [...], "problems": [...]}."""
    found = {"verified": [], "legacy": [], "problems": []}
    try:
        chosen = selections(root, project["artifacts"])
    except (OSError, ValueError, KeyError, TypeError) as error:
        return {**found, "problems": [f"render inventory: {error}"]}
    if chosen is None:
        found["problems"].append("no render inventory (artifacts.render_inventory) selects the illustrations")
        return found
    for scene in scenes:
        selected = chosen.get(scene) or {}
        image = selected.get("image")
        if not image:
            found["problems"].append(f"{scene}: no selected illustration")
            continue
        try:
            path = project_path(root, image)
        except ValueError as error:
            found["problems"].append(f"{scene}: {error}")
            continue
        if not path.is_file():
            found["problems"].append(f"{scene}: the selected image {image} does not exist")
            continue
        if problem := image_problem(path.read_bytes(), f"{scene}: {image}"):
            found["problems"].append(problem)
            continue
        kind, problem = provenance(root, scene, selected)
        if problem:
            found["problems"].append(problem)
        else:
            found[kind].append(scene)
    return found
