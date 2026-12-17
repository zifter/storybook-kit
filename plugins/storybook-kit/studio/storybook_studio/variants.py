"""Render variants of each scene and the selection that build_edition.py uses.

The Kit records one composition per `scenes/<S>/attempts/vNN/` folder (prompt.md,
checks.json, style.json) and one receipt per generator call in
`renders/<asset-id>/attempts/vNN.json`; a succeeded receipt names the stored image
in `result`. The render inventory (`artifacts.render_inventory`) points each scene
asset's `selected` at an image and the attempt that produced it. Selecting a
variant here writes exactly that pointer and keeps every attempt.
"""

import hashlib
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .library import (
    IMAGES,
    book_page,
    library_root,
    project_file,
    read_manifest,
    read_project,
)
from .markdown import render_markdown
from .workspace import lock_workspace, write_json

router = APIRouter(prefix="/storybook/{slug}")
SCENE = re.compile(r"S[0-9]+")
SCENE_HEADING = re.compile(r"^#{1,6}[ \t]+(S[0-9]+)\b", re.MULTILINE)
VERSION = re.compile(r"v([0-9]+)")
RECEIPT = re.compile(r"v([0-9]+)\.json")
SPEC = re.compile(r"spec-v([0-9]+)\.md")
DEFAULT_INVENTORY = "artbook/render-inventory.json"


class SelectInput(BaseModel):
    receipt: str = Field(max_length=1024)
    previous: str | None = Field(default=None, max_length=1024)


def check_scene(scene: str) -> str:
    if not SCENE.fullmatch(scene):
        raise HTTPException(404, "Scene not found")
    return scene


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def numbered(folder: Path, pattern: re.Pattern, directories: bool) -> list[tuple[int, Path]]:
    if folder.is_symlink() or not folder.is_dir():
        return []
    found = []
    for path in folder.iterdir():
        match = pattern.fullmatch(path.name)
        if match and not path.is_symlink() and (path.is_dir() if directories else path.is_file()):
            found.append((int(match[1]), path))
    return sorted(found)


def relative(folder: Path, path: Path) -> str:
    return path.relative_to(folder).as_posix()


def inventory(folder: Path, files: dict[str, Path]) -> dict:
    path = files.get("render_inventory")
    if path is None:
        return {"schema_version": 1, "assets": []}
    data = read_json(path)
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("Unsupported render inventory schema")
    if not isinstance(data.get("assets"), list):
        raise ValueError("The render inventory has no assets list")
    return data


def scene_asset(data: dict, scene: str) -> dict | None:
    for asset in data["assets"]:
        if (
            isinstance(asset, dict)
            and asset.get("kind") == "scene"
            and str(asset.get("id", "")).upper() == scene
        ):
            return asset
    return None


def selection(data: dict, scene: str) -> dict | None:
    asset = scene_asset(data, scene)
    selected = asset.get("selected") if asset else None
    return selected if isinstance(selected, dict) and selected.get("image") else None


def scene_order(folder: Path, files: dict[str, Path], data: dict) -> list[str]:
    """Scenes in reading order: scene_order, manuscript headings, then any others found."""
    manifest = read_manifest(folder.parent, folder.name)
    order = []
    listed = manifest.get("scene_order")
    if isinstance(listed, list):
        order.extend(item for item in listed if isinstance(item, str) and SCENE.fullmatch(item))
    if "manuscript" in files:
        try:
            order.extend(SCENE_HEADING.findall(files["manuscript"].read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError):
            pass
    others = []
    for name in ("scenes", "renders"):
        directory = folder / name
        if directory.is_dir() and not directory.is_symlink():
            others.extend(path.name.upper() for path in directory.iterdir() if path.is_dir())
    others.extend(
        str(asset.get("id", "")).upper()
        for asset in data["assets"]
        if isinstance(asset, dict) and asset.get("kind") == "scene"
    )
    order.extend(sorted((s for s in others if SCENE.fullmatch(s)), key=lambda s: int(s[1:])))
    return list(dict.fromkeys(order))


def image_path(folder: Path, value) -> str | None:
    try:
        path = project_file(folder, value)
    except (OSError, ValueError):
        return None
    return relative(folder, path) if path.suffix.lower() in IMAGES else None


def read_receipt(folder: Path, path: Path) -> dict:
    """A receipt summary for Studio; never raises for a damaged receipt."""
    entry = {
        "receipt": relative(folder, path),
        "version": path.stem,
        "status": "unreadable",
        "image": None,
        "verified": False,
    }
    try:
        data = read_json(path)
    except (OSError, ValueError):
        return entry
    if not isinstance(data, dict):
        return entry
    entry["status"] = str(data.get("status", "unknown"))
    for key in ("generator", "backend", "prompt", "checks", "request_id", "error"):
        if isinstance(data.get(key), str):
            entry[key] = data[key]
    for key in ("created_at", "finished_at"):
        if isinstance(data.get(key), str):
            entry[key] = data[key]
    if isinstance(data.get("style_used"), dict):
        entry["style_used"] = data["style_used"]
    if isinstance(data.get("settings"), dict):
        entry["settings"] = data["settings"]
    entry["inputs"] = [
        {key: item.get(key) for key in ("role", "id", "path")}
        for item in data.get("inputs", [])
        if isinstance(item, dict)
    ]
    result = data.get("result")
    if entry["status"] == "succeeded" and isinstance(result, dict):
        image = image_path(folder, result.get("path"))
        if image:
            entry["image"] = image
            entry["sha256"] = result.get("sha256")
            try:
                entry["verified"] = digest(folder / image) == result.get("sha256")
            except OSError:
                entry["verified"] = False
    prompt = entry.get("prompt", "")
    match = re.fullmatch(r"(scenes/S[0-9]+/attempts/v[0-9]+)/[^/]+", prompt)
    if match:
        entry["composition"] = match[1]
    return entry


def compositions(folder: Path, scene: str) -> list[dict]:
    found = []
    for _, path in numbered(folder / "scenes" / scene / "attempts", VERSION, True):
        entry = {"path": relative(folder, path), "version": path.name, "files": []}
        for name in ("prompt.md", "checks.json", "style.json"):
            if (path / name).is_file() and not (path / name).is_symlink():
                entry["files"].append(name)
        try:
            style = read_json(path / "style.json")
            if isinstance(style, dict):
                entry["style"] = style
        except (OSError, ValueError):
            pass
        found.append(entry)
    return found


def scene_spec(folder: Path, scene: str) -> str | None:
    specs = numbered(folder / "scenes" / scene, SPEC, False)
    return relative(folder, specs[-1][1]) if specs else None


def scene_variants(folder: Path, files: dict[str, Path], scene: str) -> dict:
    data = inventory(folder, files)
    selected = selection(data, scene)
    receipts = [
        read_receipt(folder, path)
        for _, path in numbered(folder / "renders" / scene.lower() / "attempts", RECEIPT, False)
    ]
    attempt = str((selected or {}).get("attempt") or "")
    by_receipt = any(entry["receipt"] == attempt for entry in receipts)
    for entry in receipts:
        # The pointer names the receipt; a legacy pointer (a style.json) matches by image.
        entry["selected"] = bool(
            selected
            and entry["image"]
            and (
                entry["receipt"] == attempt
                if by_receipt
                else selected.get("image") == entry["image"]
            )
        )
    items = compositions(folder, scene)
    for item in items:
        item["receipts"] = [
            entry["receipt"] for entry in receipts if entry.get("composition") == item["path"]
        ]
    return {
        "scene": scene,
        "spec": scene_spec(folder, scene),
        "selected": selected,
        "selected_image": image_path(folder, selected.get("image")) if selected else None,
        "variants": receipts,
        "compositions": items,
    }


def book_folder(slug: str) -> tuple[Path, str, dict[str, Path]]:
    root = library_root()
    title, files = read_project(root, slug)
    return (root / slug).resolve(), title, files


@router.get("/api/scenes")
def api_scenes(slug: str):
    folder, _, files = book_folder(slug)
    data = inventory(folder, files)
    scenes = []
    for scene in scene_order(folder, files, data):
        receipts = numbered(folder / "renders" / scene.lower() / "attempts", RECEIPT, False)
        selected = selection(data, scene)
        scenes.append(
            {
                "scene": scene,
                "selected": selected,
                "selected_image": image_path(folder, selected.get("image")) if selected else None,
                "variants": len(receipts),
                "compositions": len(numbered(folder / "scenes" / scene / "attempts", VERSION, True)),
            }
        )
    return {"scenes": scenes}


@router.get("/api/scenes/{scene}")
def api_scene(slug: str, scene: str):
    folder, _, files = book_folder(slug)
    return scene_variants(folder, files, check_scene(scene))


@router.put("/api/scenes/{scene}/selection")
def api_select(slug: str, scene: str, payload: SelectInput):
    """Point the scene's inventory asset at a succeeded receipt's stored image."""
    check_scene(scene)
    folder, _, _ = book_folder(slug)
    receipt_rel = payload.receipt
    if not re.fullmatch(rf"renders/{scene.lower()}/attempts/v[0-9]+\.json", receipt_rel):
        raise ValueError("Select a receipt of this scene")
    with lock_workspace(folder):
        _, files = read_project(folder.parent, slug)
        receipt = read_receipt(folder, project_file(folder, receipt_rel))
        if receipt["status"] != "succeeded" or not receipt["image"]:
            raise ValueError("Only a succeeded attempt with a stored image can be selected")
        if not receipt["verified"]:
            raise ValueError("The stored image does not match the receipt's sha256")
        data = inventory(folder, files)
        asset = scene_asset(data, scene)
        current = selection(data, scene)
        chosen = {"image": receipt["image"], "attempt": receipt_rel}
        if current == chosen:
            return {"scene": scene, "selected": current, "changed": False}
        if (current or {}).get("image") != payload.previous:
            raise HTTPException(409, "The selection changed elsewhere. Reload the page.")
        if asset is None:
            asset = {"id": scene.lower(), "kind": "scene"}
            data["assets"].append(asset)
        asset["selected"] = chosen
        path = files.get("render_inventory")
        if path is None:
            path = folder / DEFAULT_INVENTORY
            if path.exists() or path.is_symlink():
                raise ValueError(f"{DEFAULT_INVENTORY} exists but project.json does not link it")
            path.parent.mkdir(parents=True, exist_ok=True)
            write_json(path, data)
            manifest_path = folder / "project.json"
            manifest = read_json(manifest_path)
            manifest.setdefault("artifacts", {})["render_inventory"] = DEFAULT_INVENTORY
            write_json(manifest_path, manifest)
        else:
            write_json(path, data)
    return {"scene": scene, "selected": chosen, "changed": True}


def material(slug: str, path: str) -> str:
    return f"/storybook/{slug}/materials/{quote(path)}"


def figure(slug: str, image: str | None, alt: str) -> str:
    if not image:
        return '<div class="variant-empty">No image</div>'
    url = material(slug, image) + "?raw=1"
    return (
        f'<a class="variant-preview" href="{url}" target="_blank" rel="noopener">'
        f'<img src="{url}" alt="{escape(alt, quote=True)}" loading="lazy" decoding="async"></a>'
    )


@router.get("/scenes")
def scenes_page(slug: str):
    folder, title, files = book_folder(slug)
    summary = api_scenes(slug)["scenes"]
    cards = []
    for entry in summary:
        scene = entry["scene"]
        counts = f'{entry["variants"]} variant{"s" if entry["variants"] != 1 else ""}'
        if entry["compositions"]:
            counts += f' · {entry["compositions"]} composition'
            counts += "s" if entry["compositions"] != 1 else ""
        state = "Selected" if entry["selected_image"] else "No selection"
        cards.append(
            f'<a class="card scene-card" href="/storybook/{slug}/scenes/{scene}">'
            + (
                f'<img src="{material(slug, entry["selected_image"])}?raw=1" alt="" loading="lazy">'
                if entry["selected_image"]
                else '<div class="variant-empty">No selection</div>'
            )
            + f"<div><h2>{scene}</h2><p>{counts}</p><p>{state}</p></div></a>"
        )
    content = (
        "<h1>Render variants</h1>"
        "<p>Every attempt the Kit recorded for each scene. Selecting a variant updates the "
        "render inventory; the next <code>build_edition.py</code> uses it.</p>"
        + ('<div class="grid">' + "".join(cards) + "</div>" if cards else "<p>No scenes yet.</p>")
    )
    return book_page(
        slug, title, files, "scenes", f"Render variants · {title}", content, workspace=False
    )


def describe(entry: dict) -> str:
    rows = []
    for label, key in (
        ("Status", "status"),
        ("Generator", "generator"),
        ("Backend", "backend"),
        ("Created", "created_at"),
        ("Request", "request_id"),
    ):
        if entry.get(key):
            rows.append(f"<dt>{label}</dt><dd>{escape(str(entry[key]))}</dd>")
    style = entry.get("style_used")
    if isinstance(style, dict) and style.get("id"):
        rows.append(
            f"<dt>Style</dt><dd>{escape(str(style['id']))} {escape(str(style.get('revision', '')))}"
            "</dd>"
        )
    if entry.get("error"):
        rows.append(f"<dt>Error</dt><dd>{escape(entry['error'])}</dd>")
    if entry["image"] and not entry["verified"]:
        rows.append("<dt>Image</dt><dd>sha256 differs from the receipt</dd>")
    return "<dl>" + "".join(rows) + "</dl>"


def links(slug: str, entry: dict) -> str:
    items = [f'<a href="{material(slug, entry["receipt"])}?raw=1">receipt</a>']
    if entry.get("prompt"):
        items.append(f'<a href="{material(slug, entry["prompt"])}">prompt</a>')
    inputs = [
        f'<a href="{material(slug, item["path"])}?raw=1">{escape(str(item.get("role")))}: '
        f"{escape(str(item.get('id')))}</a>"
        for item in entry.get("inputs", [])
        if isinstance(item.get("path"), str)
    ]
    out = '<p class="variant-links">' + " · ".join(items) + "</p>"
    if inputs:
        out += '<p class="variant-inputs">Inputs: ' + ", ".join(inputs) + "</p>"
    return out


@router.get("/scenes/{scene}")
def scene_page(slug: str, scene: str):
    folder, title, files = book_folder(slug)
    data = scene_variants(folder, files, check_scene(scene))
    spec_html = "<p>No scene spec.</p>"
    if data["spec"]:
        spec_path = folder / data["spec"]
        _, spec_html = render_markdown(spec_path.read_text(encoding="utf-8"), lambda t, i: None)
        spec_html += (
            f'<p class="variant-links"><a href="{material(slug, data["spec"])}">'
            f"{escape(data['spec'])}</a></p>"
        )
    selected = data["selected"]
    selected_html = figure(slug, data["selected_image"], f"{scene}, selected")
    if selected:
        selected_html += f'<p class="variant-links">{escape(selected["image"])}'
        if selected.get("attempt"):
            selected_html += f" · from {escape(str(selected['attempt']))}"
        selected_html += "</p>"
    else:
        selected_html = '<div class="variant-empty">Nothing selected yet</div>'
    cards = []
    for entry in reversed(data["variants"]):
        chosen = entry["selected"]
        button = ""
        if entry["image"] and entry["verified"]:
            button = (
                f'<button type="button" class="variant-select" aria-pressed="{str(chosen).lower()}">'
                f"{'Selected' if chosen else 'Select this variant'}</button>"
            )
        cards.append(
            f'<article class="art-card variant-card{" art-card-selected" if chosen else ""}" '
            f'data-receipt="{escape(entry["receipt"], quote=True)}" '
            f'data-image="{escape(entry["image"] or "", quote=True)}">'
            + figure(slug, entry["image"], f"{scene} {entry['version']}")
            + f'<div class="art-copy"><h3>{escape(entry["version"])}'
            + (' <span class="variant-badge">selected</span>' if chosen else "")
            + "</h3>"
            + describe(entry)
            + links(slug, entry)
            + button
            + '<ul class="art-comments" aria-label="Comments"></ul>'
            '<form class="art-comment"><label>Comment on this variant'
            '<textarea required maxlength="4000" rows="2"></textarea></label>'
            '<button type="submit">Add comment</button></form>'
            '<p class="art-status" role="status"></p></div></article>'
        )
    pending = [item for item in data["compositions"] if not item["receipts"]]
    composed = ""
    if pending:
        composed = (
            "<h2 class=\"variants-pending\">Compositions without a recorded render</h2><ul>"
            + "".join(
                f'<li><a href="{material(slug, item["path"] + "/prompt.md")}">'
                f"{escape(item['path'])}</a></li>"
                if "prompt.md" in item["files"]
                else f"<li>{escape(item['path'])}</li>"
                for item in pending
            )
            + "</ul>"
        )
    previous_value = escape((selected or {}).get("image") or "", quote=True)
    content = (
        f'<h1>{scene} · render variants</h1><p><a href="/storybook/{slug}/scenes">'
        "← All scenes</a></p>"
        f'<div class="scene-compare"><section class="scene-spec project-document">'
        f"<h2>Scene spec</h2>{spec_html}</section>"
        f'<section class="scene-selected"><h2>Selected</h2>{selected_html}</section></div>'
        f'<section id="variants" data-scene="{scene}" data-previous="{previous_value}">'
        f"<h2>Variants ({len(data['variants'])})</h2>"
        + (
            '<div class="art-grid">' + "".join(cards) + "</div>"
            if cards
            else "<p>No recorded attempts for this scene.</p>"
        )
        + "</section>"
        + composed
        + '<script src="/static/variants.js" defer></script>'
    )
    return book_page(
        slug, title, files, "scenes", f"{scene} · {title}", content, workspace=False
    )
