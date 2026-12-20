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
from .previews import preview_img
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


def read_receipt(folder: Path, path: Path, verify: bool = True) -> dict:
    """A receipt summary for Studio; never raises for a damaged receipt. Without
    `verify` the stored image is not hashed (for counts)."""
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
                entry["verified"] = verify and digest(folder / image) == result.get("sha256")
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
        receipts = [
            read_receipt(folder, path, verify=False)
            for _, path in numbered(folder / "renders" / scene.lower() / "attempts", RECEIPT, False)
        ]
        selected = selection(data, scene)
        attempt = str((selected or {}).get("attempt") or "")
        image = image_path(folder, selected.get("image")) if selected else None
        matched = any(
            entry["receipt"] == attempt or (image and entry["image"] == image) for entry in receipts
        )
        scenes.append(
            {
                "scene": scene,
                "selected": selected,
                "selected_image": image,
                "selected_receipt": bool(selected and matched),
                "variants": len(receipts),
                "images": sum(1 for entry in receipts if entry["image"]),
                "failed": sum(1 for entry in receipts if entry["status"] == "failed"),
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
        f'<a class="variant-preview" href="{url}" target="_blank" rel="noopener" '
        f'aria-label="{escape("Open the original image: " + alt, quote=True)}">'
        + preview_img(slug, image, alt, 1280, "(max-width: 760px) 100vw, 50vw")
        + "</a>"
    )


def plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def scene_counts(entry: dict) -> str:
    """'2 images · 1 failed · 1 composition' for the scene index."""
    parts = [plural(entry["images"], "image")]
    if entry["failed"]:
        parts.append(
            f'<a href="/storybook/{{slug}}/scenes/{entry["scene"]}#failed">'
            f"{entry['failed']} failed</a>"
        )
    other = entry["variants"] - entry["images"] - entry["failed"]
    if other > 0:
        parts.append(f"{other} other")
    if entry["compositions"]:
        parts.append(plural(entry["compositions"], "composition"))
    return " · ".join(parts)


@router.get("/scenes")
def scenes_page(slug: str):
    folder, title, files = book_folder(slug)
    summary = api_scenes(slug)["scenes"]
    cards = []
    for entry in summary:
        scene = entry["scene"]
        counts = scene_counts(entry).replace("{slug}", slug)
        if entry["selected_image"]:
            state = (
                "Selected" if entry["selected_receipt"] else "Selected image · no matching receipt"
            )
        else:
            state = "No selection"
        cards.append(
            '<article class="card scene-card">'
            f'<a class="scene-card-link" href="/storybook/{slug}/scenes/{scene}">'
            + (
                preview_img(slug, entry["selected_image"], "", 640, "(max-width: 560px) 100vw, 320px")
                if entry["selected_image"]
                else '<div class="variant-empty">No selection</div>'
            )
            + f"<h2>{scene}</h2></a><div><p>{counts}</p><p>{state}</p></div></article>"
        )
    content = (
        "<h1>Render variants</h1>"
        "<p>Every attempt the Kit recorded for each scene, in reading order. Selecting a "
        "variant changes the render inventory for the <strong>next</strong> "
        "<code>build_edition.py</code>; editions already built stay as they are.</p>"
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
        ("Finished", "finished_at"),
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


def receipt_url(slug: str, scene: str, entry: dict) -> str:
    return f"/storybook/{slug}/scenes/{scene}/attempts/{entry['version']}"


def input_link(slug: str, folder: Path, item: dict) -> str:
    """An input of a render: linked when Studio can show it, else its path as text."""
    label = f"{escape(str(item.get('role')))}: {escape(str(item.get('id')))}"
    path = item.get("path")
    if not isinstance(path, str):
        return label
    try:
        target = project_file(folder, path)
    except (OSError, ValueError):
        return f"{label} <small>(missing: {escape(path)})</small>"
    suffix = target.suffix.lower()
    if suffix in IMAGES:
        return f'<a href="{material(slug, path)}?raw=1">{label}</a>'
    if suffix in {".md", ".txt"}:
        return f'<a href="{material(slug, path)}">{label}</a>'
    return f"{label} <small>({escape(path)})</small>"


def links(slug: str, folder: Path, scene: str, entry: dict) -> str:
    items = [f'<a href="{receipt_url(slug, scene, entry)}">Receipt details</a>']
    if entry.get("prompt"):
        items.append(f'<a href="{material(slug, entry["prompt"])}">Prompt</a>')
    inputs = [input_link(slug, folder, item) for item in entry.get("inputs", [])]
    out = '<p class="variant-links">' + " · ".join(items) + "</p>"
    if inputs:
        out += '<p class="variant-inputs">Inputs: ' + ", ".join(inputs) + "</p>"
    return out


def compare_side(
    slug: str, scene: str, label: str, entry: dict | None, image: str | None, note: str
) -> str:
    if entry is None and image is None:
        return (
            f'<figure class="compare-side"><figcaption><strong>{label}</strong> · '
            "choose an attempt above</figcaption>"
            '<div class="variant-empty">Nothing to compare yet</div></figure>'
        )
    name = entry["version"] if entry else "selected image"
    return (
        f'<figure class="compare-side" data-side="{label}">'
        + figure(slug, image, f"{scene} {name}")
        + f"<figcaption><strong>{label}</strong> · {escape(name)}"
        + (f" · {note}" if note else "")
        + (f' · <a href="#attempt-{entry["version"]}">Details</a>' if entry else "")
        + "</figcaption></figure>"
    )


def scene_pager(slug: str, scene: str, order: list[str]) -> str:
    index = order.index(scene) if scene in order else -1
    parts = [f'<a href="/storybook/{slug}/scenes">← All scenes</a>']
    if index > 0:
        previous = order[index - 1]
        parts.append(f'<a rel="prev" href="/storybook/{slug}/scenes/{previous}">‹ {previous}</a>')
    if 0 <= index < len(order) - 1:
        following = order[index + 1]
        parts.append(f'<a rel="next" href="/storybook/{slug}/scenes/{following}">{following} ›</a>')
    return '<nav class="scene-pager" aria-label="Scenes">' + "".join(parts) + "</nav>"


def attempt_card(slug: str, folder: Path, scene: str, entry: dict) -> str:
    chosen = entry["selected"]
    version = escape(entry["version"])
    target = f"{scene} {version}"
    button = ""
    if entry["image"] and entry["verified"]:
        button = (
            '<div class="variant-select-row">'
            f'<button type="button" class="variant-select" aria-pressed="{str(chosen).lower()}">'
            + (
                "Selected for the next build"
                if chosen
                else f"Select {target} for the next build"
            )
            + "</button>"
            '<p class="variant-select-help">The next <code>build_edition.py</code> uses the '
            "selected image; editions already built stay unchanged.</p>"
            '<p class="variant-select-status" role="status"></p></div>'
        )
    failed = ' id="failed"' if entry["status"] == "failed" else ""
    return (
        f'<article class="art-card variant-card{" art-card-selected" if chosen else ""}" '
        f'id="attempt-{version}" data-version="{version}" '
        f'data-receipt="{escape(entry["receipt"], quote=True)}" '
        f'data-image="{escape(entry["image"] or "", quote=True)}">'
        + figure(slug, entry["image"], f"{scene} {entry['version']}")
        + f'<div class="art-copy"><h3{failed}>{version} · {escape(entry["status"])}'
        + (' <span class="variant-badge">selected</span>' if chosen else "")
        + "</h3>"
        + button
        + '<details class="variant-details"><summary>Receipt summary and inputs</summary>'
        + describe(entry)
        + links(slug, folder, scene, entry)
        + "</details>"
        + '<ul class="art-comments" aria-label="Comments"></ul>'
        f'<form class="art-comment"><label>Comment on {target}'
        '<textarea maxlength="4000" rows="2"></textarea></label>'
        '<button type="submit">Add comment</button>'
        '<p class="art-status" role="status"></p></form></div></article>'
    )


@router.get("/scenes/{scene}")
def scene_page(slug: str, scene: str, a: str | None = None, b: str | None = None):
    folder, title, files = book_folder(slug)
    data = scene_variants(folder, files, check_scene(scene))
    order = scene_order(folder, files, inventory(folder, files))
    spec_html = "<p>No scene spec.</p>"
    spec_name = ""
    if data["spec"]:
        spec_path = folder / data["spec"]
        _, spec_html = render_markdown(spec_path.read_text(encoding="utf-8"), lambda t, i: None)
        spec_html = re.sub(r"<(/?)h1\b", r"<\1h3", spec_html)
        spec_name = data["spec"]
        spec_html += (
            f'<p class="variant-links"><a href="{material(slug, data["spec"])}">'
            f"{escape(data['spec'])}</a></p>"
        )
    selected = data["selected"]
    variants = data["variants"]
    by_version = {entry["version"]: entry for entry in variants}
    chosen = next((entry for entry in variants if entry["selected"]), None)
    with_image = [entry for entry in reversed(variants) if entry["image"]]
    side_a = by_version.get(a or "") or chosen
    side_b = by_version.get(b or "") or next(
        (entry for entry in with_image if entry is not side_a), None
    )
    image_a = side_a["image"] if side_a else data["selected_image"]
    note_a = ""
    if side_a is None and data["selected_image"]:
        note_a = "no matching receipt"
    elif side_a is not None and side_a["selected"]:
        note_a = "selected baseline"
    side_b_note = "selected" if side_b and side_b["selected"] else ""
    strip = []
    for entry in reversed(variants):
        version = escape(entry["version"])
        role = (
            " A" if side_a is entry else (" B" if side_b is entry else "")
        )
        thumb = (
            preview_img(slug, entry["image"], "", 320, "160px")
            if entry["image"]
            else '<span class="variant-empty">No image</span>'
        )
        compare_b = f"?a={quote(side_a['version'])}&" if side_a else "?"
        compare_a = f"?b={quote(side_b['version'])}&" if side_b else "?"
        strip.append(
            f'<li class="attempt-thumb{" is-selected" if entry["selected"] else ""}'
            f'{" is-compared" if role else ""}">'
            f'<a href="#attempt-{version}" aria-label="{scene} {version}: details">{thumb}</a>'
            f'<span>{version} · {escape(entry["status"])}'
            + (" · selected" if entry["selected"] else "")
            + (f" ·{role}" if role else "")
            + "</span>"
            + (
                f'<span class="attempt-compare"><a href="{compare_a}a={version}#compare" '
                f'aria-label="Show {version} as A">A</a>'
                f'<a href="{compare_b}b={version}#compare" aria-label="Show {version} as B">B</a>'
                "</span>"
                if entry["image"]
                else ""
            )
            + "</li>"
        )
    strip_html = (
        '<section class="attempt-strip" aria-label="All attempts">'
        f"<h2>Attempts ({len(variants)})</h2>"
        + (f'<ol>{"".join(strip)}</ol>' if strip else "<p>No recorded attempts for this scene.</p>")
        + "</section>"
    )
    compare = (
        '<section id="compare" class="compare-pair" aria-label="Compare two images">'
        + compare_side(slug, scene, "A", side_a, image_a, note_a)
        + compare_side(slug, scene, "B", side_b, side_b["image"] if side_b else None, side_b_note)
        + "</section>"
    )
    selection_note = ""
    if selected and not chosen:
        selection_note = (
            '<p class="variant-note">The selected image '
            f"<code>{escape(selected['image'])}</code> has no matching receipt here. It stays "
            "selected until you choose another attempt.</p>"
        )
    elif selected and selected.get("attempt"):
        selection_note = (
            f'<p class="variant-note">Selected for the next build: '
            f"<code>{escape(str(selected['attempt']))}</code></p>"
        )
    cards = [attempt_card(slug, folder, scene, entry) for entry in reversed(variants)]
    pending = [item for item in data["compositions"] if not item["receipts"]]
    composed = ""
    if pending:
        composed = (
            '<h2 class="variants-pending">Compositions without a recorded render</h2><ul>'
            + "".join(
                f'<li><a href="{material(slug, item["path"] + "/prompt.md")}">'
                f"{escape(item['path'])}</a></li>"
                if "prompt.md" in item["files"]
                else f"<li>{escape(item['path'])}</li>"
                for item in pending
            )
            + "</ul>"
        )
    reading = (
        f' · <a href="/storybook/{slug}/view/preview#edition-{scene}">Scene in the built edition</a>'
        if "preview" in files or "edition" in files
        else ""
    )
    scene_thread = (
        '<section class="scene-thread" data-scene-thread>'
        f"<h2>Comments on {scene}</h2>"
        '<ul class="art-comments" aria-label="Scene comments"></ul>'
        f'<form class="art-comment"><label>Comment on scene {scene}'
        '<textarea maxlength="4000" rows="2"></textarea></label>'
        '<button type="submit">Add comment</button>'
        '<p class="art-status" role="status"></p></form>'
        f'<p class="variant-links">Comments here are about the scene as a whole{reading}.</p>'
        "</section>"
    )
    previous_value = escape((selected or {}).get("image") or "", quote=True)
    content = (
        f"<h1>{scene} · render variants</h1>"
        + scene_pager(slug, scene, order)
        + '<div class="scene-workspace">'
        '<aside class="scene-spec-panel" aria-label="Scene spec">'
        '<details class="scene-spec project-document" open>'
        f"<summary>Spec{' · ' + escape(spec_name) if spec_name else ''}</summary>"
        f"{spec_html}</details></aside>"
        '<div class="scene-main">'
        + strip_html
        + compare
        + selection_note
        + "</div></div>"
        + f'<section id="variants" data-scene="{scene}" data-previous="{previous_value}">'
        f"<h2>Attempt details ({len(variants)})</h2>"
        + ('<div class="art-grid">' + "".join(cards) + "</div>" if cards else "")
        + "</section>"
        + composed
        + scene_thread
        + scene_pager(slug, scene, order)
        + '<script src="/static/drafts.js" defer></script>'
        '<script src="/static/variants.js" defer></script>'
    )
    return book_page(
        slug, title, files, "scenes", f"{scene} · {title}", content, workspace=False
    )


def json_block(value) -> str:
    return f"<pre>{escape(json.dumps(value, ensure_ascii=False, indent=2))}</pre>"


@router.get("/scenes/{scene}/attempts/{version}")
def receipt_page(slug: str, scene: str, version: str):
    """One render receipt, read-only: status, time, inputs, checks and the raw record."""
    folder, title, files = book_folder(slug)
    check_scene(scene)
    if not VERSION.fullmatch(version):
        raise HTTPException(404, "Attempt not found")
    path = folder / "renders" / scene.lower() / "attempts" / f"{version}.json"
    try:
        path = project_file(folder, path.relative_to(folder).as_posix())
    except ValueError:
        raise HTTPException(404, "Attempt not found") from None
    entry = read_receipt(folder, path)
    data = scene_variants(folder, files, scene)
    entry["selected"] = any(
        item["version"] == version and item["selected"] for item in data["variants"]
    )
    try:
        raw = read_json(path)
    except (OSError, ValueError) as error:
        raw = {"error": f"Cannot read the receipt: {error}"}
    checks = ""
    checks_path = entry.get("checks")
    if isinstance(checks_path, str):
        try:
            checks_file = project_file(folder, checks_path)
            checks = (
                f"<h2>Checks · <code>{escape(checks_path)}</code></h2>"
                + json_block(read_json(checks_file))
            )
        except (OSError, ValueError):
            checks = f"<h2>Checks</h2><p>Not available: <code>{escape(checks_path)}</code></p>"
    inputs = "".join(f"<li>{input_link(slug, folder, item)}</li>" for item in entry["inputs"])
    back = f"/storybook/{slug}/scenes/{scene}#attempt-{version}"
    content = (
        f"<h1>{scene} {escape(version)} · receipt</h1>"
        f'<p><a href="{back}">← Back to {scene} {escape(version)}</a></p>'
        f"<p><code>{escape(entry['receipt'])}</code>"
        + (" · selected for the next build" if entry["selected"] else "")
        + "</p>"
        '<div class="receipt-layout">'
        + figure(slug, entry["image"], f"{scene} {version}")
        + "<div>"
        + describe(entry)
        + (f"<h2>Inputs</h2><ul>{inputs}</ul>" if inputs else "<p>No recorded inputs.</p>")
        + (
            f'<p><a href="{material(slug, entry["prompt"])}">Prompt · '
            f"{escape(entry['prompt'])}</a></p>"
            if entry.get("prompt")
            else ""
        )
        + "</div></div>"
        + checks
        + '<details class="receipt-raw"><summary>Full receipt (JSON)</summary>'
        + json_block(raw)
        + "</details>"
    )
    return book_page(
        slug,
        title,
        files,
        "scenes",
        f"{scene} {version} receipt · {title}",
        content,
        workspace=False,
    )
