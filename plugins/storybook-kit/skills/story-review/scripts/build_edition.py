#!/usr/bin/env python3
"""Build a reading edition from the active scene-based manuscript.

By default the edition is one self-contained HTML file with embedded images;
--language builds a translation listed in project.json instead of the primary
language. With --external-assets it is a new directory with edition.json,
index.html and one image file per scene, for websites that load and resize
images themselves; a book with translations also gets edition.<lang>.json and
index.<lang>.html per translation, sharing the same images.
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
import base64
import json
import os
import re
import shutil
import tempfile
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

from project_files import LANGUAGE, project_path, read_project, translation, translations

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-write/scripts"))
from story_text import COMMENT, manuscript_problems, words_digest  # noqa: E402

SCENE = re.compile(r"^## (S[0-9]+) \| (.+?) \| (.+)$", re.MULTILINE)
LINK = re.compile(r"\[([^\[\]\n]+)\]\(([^()\s]+)\)")
IMAGE_TYPES = {".jpeg": "jpeg", ".jpg": "jpeg", ".png": "png", ".webp": "webp"}
EXTENSIONS = {"jpeg": ".jpg", "png": ".png", "webp": ".webp"}
JPEG_FRAMES = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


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


def illustration(root, scene, selected, preview):
    """Return (media, bytes) for the scene's selected image, or None in a preview."""
    image = selected.get(scene) if selected is not None else f"scenes/{scene}.jpg"
    path = project_path(root, image) if image else None
    if path is None or not path.is_file():
        if preview:
            return None
        raise ValueError(f"{scene}: no selected illustration")
    media = IMAGE_TYPES.get(path.suffix.lower())
    if not media:
        raise ValueError(f"{scene}: unsupported image format {path.suffix}")
    content = path.read_bytes()
    if not content:
        raise ValueError(f"{scene}: empty image")
    return media, content


def read_book(project_dir, preview=False, language=None):
    """Parse one language of the book; None or the primary tag means the primary."""
    root = project_dir.resolve()
    project = read_project(root)
    paths = project["artifacts"]
    fallback_title = project["title"]
    manuscript_path = paths["manuscript"]
    if language is not None and language != project.get("language"):
        entry = translation(project, language)
        manuscript_path = entry["manuscript"]
        fallback_title = entry.get("title") or fallback_title
    else:
        language = project.get("language")
    manuscript = project_path(root, manuscript_path)
    raw = manuscript.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    structure = manuscript_problems(raw)
    if structure:
        raise ValueError(f"{manuscript_path}: " + "; ".join(structure))
    # Editorial comments are never reader text: approval ignores them, so the edition does too.
    source = reader_text(COMMENT.sub("", raw), manuscript, root)
    selected = scene_images(root, paths)
    intro, *parts = SCENE.split(source)
    if not parts:
        raise ValueError(
            "Expected scene headings in the form '## S01 | Title | Image description'"
        )
    first, separator, credit = intro.strip().partition("\n")
    title = first.removeprefix("# ") if first.startswith("# ") else fallback_title
    if not first.startswith("# "):
        credit = first + separator + credit
    scenes = []
    seen = set()
    for index in range(0, len(parts), 4):
        scene, heading, alt, body = parts[index : index + 4]
        if scene in seen:
            raise ValueError(f"Duplicate scene heading: {scene}")
        seen.add(scene)
        scenes.append(
            {
                "id": scene,
                "heading": heading,
                "alt": alt,
                "paragraphs": [
                    paragraph
                    for paragraph in re.split(r"\n[ \t]*\n+", body.strip())
                    if paragraph.strip()
                ],
                "image": illustration(root, scene, selected, preview),
            }
        )
    return {
        "root": root,
        "id": project["id"],
        "language": language,
        "title": title,
        "credit": credit.strip(),
        "scenes": scenes,
        # The text this edition was built from, as approval.py hashes it.
        "source": {"manuscript": manuscript_path, "text_sha256": words_digest(raw)},
    }


def read_books(project_dir, preview=False):
    """Return the primary book and then every translation, checked to share scenes."""
    project = read_project(project_dir.resolve())
    primary = read_book(project_dir, preview)
    books = [primary]
    seen = {project.get("language")}
    scenes = [scene["id"] for scene in primary["scenes"]]
    for entry in translations(project):
        language = entry.get("language")
        if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
            raise ValueError(f"Invalid translation language tag: {language!r}")
        if language in seen:
            raise ValueError(f"Translation language {language!r} is repeated")
        seen.add(language)
        book = read_book(project_dir, preview, language)
        found = [scene["id"] for scene in book["scenes"]]
        if found != scenes:
            raise ValueError(
                f"Translation {language}: scenes {' '.join(found)} differ from "
                f"the primary scenes {' '.join(scenes)}"
            )
        books.append(book)
    return books


def render(book, figure):
    navigation = []
    reading = []
    for scene in book["scenes"]:
        key = scene["id"]
        navigation.append(f'<li><a href="#{key}">{escape(scene["heading"])}</a></li>')
        paragraphs = "\n".join(
            f"<p>{escape(paragraph)}</p>" for paragraph in scene["paragraphs"]
        )
        reading.append(
            f'<section id="{key}"><h2>{escape(scene["heading"])}</h2>'
            f"{paragraphs}{figure(scene)}</section>"
        )
    fields = {
        "title": escape(book["title"]),
        "credit": escape(book["credit"]),
        "navigation": "\n".join(navigation),
        "reading": "\n".join(reading),
    }
    root = book["root"]
    if (root / "reader.html").is_file():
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


def embedded_figure(scene):
    if scene["image"] is None:
        return ""
    media, content = scene["image"]
    payload = base64.b64encode(content).decode("ascii")
    return (
        f'<figure data-scene="{scene["id"]}"><img '
        f'src="data:image/{media};base64,{payload}" alt="{escape(scene["alt"])}"></figure>'
    )


def build(project_dir, preview=False, language=None):
    """Return the self-contained HTML edition in one language."""
    return render(read_book(project_dir, preview, language), embedded_figure)


def external_edition(book, suffix="", listed=None):
    """Return (files, manifest) for an edition with separate image files.

    suffix names the language files (".ru" gives edition.ru.json and
    index.ru.html); listed is the primary manifest's list of translations.
    """
    files = {}
    entries = []
    for scene in book["scenes"]:
        entry = {
            "id": scene["id"],
            "heading": scene["heading"],
            "alt": scene["alt"],
            "paragraphs": [paragraph.strip() for paragraph in scene["paragraphs"]],
            "image": None,
            "width": None,
            "height": None,
        }
        if scene["image"] is not None:
            media, content = scene["image"]
            size = image_size(content, media)
            if size is None:
                raise ValueError(
                    f"{scene['id']}: cannot read the size of the {media} image"
                )
            name = f"images/{scene['id']}{EXTENSIONS[media]}"
            files[name] = content
            entry.update(image=name, width=size[0], height=size[1])
        entries.append(entry)
    sizes = {entry["id"]: entry for entry in entries}

    def figure(scene):
        entry = sizes[scene["id"]]
        if entry["image"] is None:
            return ""
        return (
            f'<figure data-scene="{scene["id"]}"><img src="{entry["image"]}" '
            f'width="{entry["width"]}" height="{entry["height"]}" '
            f'alt="{escape(scene["alt"])}" loading="lazy" decoding="async"></figure>'
        )

    html = f"index{suffix}.html"
    files[html] = render(book, figure).encode("utf-8")
    manifest = {"schema_version": 1, "id": book["id"]}
    if book.get("language"):
        manifest["language"] = book["language"]
    manifest.update(
        title=book["title"], credit=book["credit"], html=html, scenes=entries
    )
    if book.get("source"):
        manifest["source"] = book["source"]
    if listed:
        manifest["translations"] = listed
    files[f"edition{suffix}.json"] = (
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    return files, manifest


def multilingual_edition(books):
    """Return the files of one edition directory holding every language."""
    primary, *others = books
    listed = [
        {"language": book["language"], "edition": f"edition.{book['language']}.json"}
        for book in others
    ]
    files, _ = external_edition(primary, "", listed)
    for book in others:
        more, _ = external_edition(book, f".{book['language']}")
        for name, content in more.items():
            if name in files and files[name] != content:
                raise ValueError(f"Translation {book['language']}: {name} differs")
            files[name] = content
    return files


def write_directory(output, files):
    """Create output with files, all at once; never replace an existing path."""
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}.", dir=output.parent))
    try:
        umask = os.umask(0)
        os.umask(umask)
        staging.chmod(0o777 & ~umask)
        for name, content in files.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        if output.exists() or output.is_symlink():
            raise FileExistsError(f"Output already exists: {output}")
        staging.rename(output)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="directory with project.json")
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="new HTML file, or new directory with --external-assets",
    )
    parser.add_argument(
        "--preview", action="store_true", help="allow missing illustrations"
    )
    parser.add_argument(
        "--language",
        help="build this translation (a language tag from project.json translations); "
        "HTML edition only",
    )
    parser.add_argument(
        "--external-assets",
        action="store_true",
        help="write edition.json, index.html and images/ instead of embedding images",
    )
    args = parser.parse_args()
    try:
        if args.external_assets:
            if args.language:
                raise ValueError(
                    "--external-assets always writes every language; omit --language"
                )
            files = multilingual_edition(read_books(args.project, args.preview))
            write_directory(args.output, files)
        else:
            html = build(args.project, args.preview, args.language)
            with args.output.open("x", encoding="utf-8") as output:
                output.write(html)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not build the book: {error}\n")
    print(args.output)


if __name__ == "__main__":
    main()
