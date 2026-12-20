#!/usr/bin/env python3
"""Check an offline illustrated HTML edition and optionally make a contact sheet."""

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
import binascii
import io
import mimetypes
import re
from collections import Counter
from dataclasses import dataclass, field
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SCENE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")


@dataclass
class Scene:
    id: str
    images: list[dict[str, str]] = field(default_factory=list)


class EditionParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.scenes: list[Scene] = []
        self.figures: list[Scene | None] = []

    def handle_starttag(self, tag: str, attributes: list[tuple[str, str | None]]) -> None:
        attrs = {key: value or "" for key, value in attributes}
        if tag == "figure":
            scene = Scene(attrs["data-scene"]) if "data-scene" in attrs else None
            self.figures.append(scene)
            if scene is not None:
                self.scenes.append(scene)
        elif tag == "img" and self.figures and self.figures[-1] is not None:
            self.figures[-1].images.append(attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == "figure" and self.figures:
            self.figures.pop()


def image_data_uri(source: str, directory: Path) -> str:
    if source.startswith("data:"):
        header, separator, payload = source.partition(",")
        if not separator or not header.endswith(";base64"):
            raise ValueError("expected a base64-encoded image")
        mime = header.removeprefix("data:").removesuffix(";base64")
        data = base64.b64decode(payload, validate=True)
    else:
        url = urlsplit(source)
        if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
            raise ValueError("expected a relative local image path or an embedded image")
        path = directory / unquote(url.path)
        mime = mimetypes.guess_type(path)[0]
        data = path.read_bytes()
        payload = base64.b64encode(data).decode("ascii")

    signatures = {
        "image/jpeg": data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9"),
        "image/png": data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(b"IEND\xaeB`\x82"),
        "image/webp": data.startswith(b"RIFF") and data[8:12] == b"WEBP"
        and int.from_bytes(data[4:8], "little") + 8 == len(data),
        "image/gif": data.startswith((b"GIF87a", b"GIF89a")) and data.endswith(b";"),
    }
    if not signatures.get(mime, False):
        raise ValueError(f"unrecognized, truncated or mislabeled image ({mime or 'unknown type'})")
    return f"data:{mime};base64,{payload}"


def review(path: Path, expected: list[str], sheet: Path | None) -> int:
    if any(not SCENE_ID.fullmatch(scene) for scene in expected) or len(set(expected)) != len(expected):
        raise ValueError("--order requires a unique, valid ID for each scene")
    parser = EditionParser()
    parser.feed(path.read_text(encoding="utf-8-sig"))
    order = [scene.id for scene in parser.scenes]
    errors = []
    duplicates = [scene for scene, count in Counter(order).items() if count > 1]
    if duplicates:
        errors.append("Duplicate scene IDs: " + ", ".join(duplicates))
    if order != expected:
        errors.append(f"Expected order: {' '.join(expected)}\nActual order:   {' '.join(order) or '(none)'}")

    cards = []
    for scene in parser.scenes:
        if len(scene.images) != 1:
            errors.append(f"{scene.id}: expected one image, found {len(scene.images)}")
            continue
        attributes = scene.images[0]
        alt = attributes.get("alt", "").strip()
        if not alt:
            errors.append(f"{scene.id}: missing image description")
        try:
            uri = image_data_uri(attributes.get("src", ""), path.parent)
        except (OSError, ValueError, binascii.Error) as error:
            errors.append(f"{scene.id}: {error}")
            continue
        if sheet:
            caption = escape(scene.id)
            description = escape(alt, quote=True)
            cards.append(
                f'<figure><img src="{uri}" alt="{description}">'
                f"<figcaption><strong>{caption}</strong> {description}</figcaption></figure>"
            )

    if errors:
        raise ValueError("\n".join(errors))
    if sheet:
        if sheet.resolve() == path.resolve():
            raise ValueError("choose a separate path for the contact sheet")
        with io.StringIO() as document:
            document.write("""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Illustration contact sheet</title>
<style>
  body{font:1rem/1.45 system-ui,sans-serif;background:#f6f2e8;color:#292e2d;margin:1.5rem}
  main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1rem}
  figure{margin:0;background:#fff;padding:.65rem}
  img{width:100%;height:auto;display:block}
  figcaption{margin-top:.55rem} strong{margin-right:.45rem}
</style>
<h1>Illustration contact sheet</h1>
<main>
""")
            document.write("\n".join(cards))
            document.write("\n</main>\n")
            sheet.write_text(document.getvalue(), encoding="utf-8")
    return len(order)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--order", nargs="+", required=True, metavar="SCENE_ID")
    parser.add_argument("--contact-sheet", type=Path)
    options = parser.parse_args()
    try:
        count = review(options.html, options.order, options.contact_sheet)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Checked {count} scenes and image descriptions in reading order.")
    if options.contact_sheet:
        print(f"Contact sheet: {options.contact_sheet}")


if __name__ == "__main__":
    main()
