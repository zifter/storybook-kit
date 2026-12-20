"""Render the book content of a Storybook Kit HTML edition in Studio."""

import re
from collections.abc import Callable
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from .contact_sheet import RASTER_DATA_URL

VOID = {"br", "hr", "img"}
CONTAINERS = {
    "a",
    "article",
    "b",
    "blockquote",
    "caption",
    "code",
    "dd",
    "details",
    "div",
    "dl",
    "dt",
    "em",
    "figcaption",
    "figure",
    "footer",
    "h1",
    "h2",
    "h3",
    "h4",
    "header",
    "i",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "small",
    "span",
    "strong",
    "sub",
    "summary",
    "sup",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "ul",
}
IGNORE = {"head", "title", "script", "style", "template", "iframe", "object", "svg", "math", "form"}
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


class EditionContent(HTMLParser):
    def __init__(self, resolve: Callable[[str, bool], str | None]) -> None:
        super().__init__()
        self.resolve = resolve
        self.content: list[str] = []
        self.open_tags: list[tuple[str, str]] = []
        self.ignored: str | None = None

    def handle_starttag(self, tag, attrs):
        if self.ignored:
            return
        if tag in IGNORE:
            self.ignored = tag
            return
        if tag not in CONTAINERS and tag not in VOID:
            return
        inputs = dict(attrs)
        output = {}
        id = inputs.get("id")
        if id and SAFE_ID.fullmatch(id):
            output["id"] = f"edition-{id}"
        scene = inputs.get("data-scene")
        if tag == "figure" and scene and SAFE_ID.fullmatch(scene):
            output["data-scene"] = scene
        if tag == "nav":
            output["aria-label"] = "Contents"
        if tag == "header" and inputs.get("class") == "cover":
            output["class"] = "edition-cover"
        if tag == "a":
            href = inputs.get("href") or ""
            anchor = unquote(href[1:]) if href.startswith("#") else ""
            link = f"#edition-{anchor}" if SAFE_ID.fullmatch(anchor) else self.resolve(href, False)
            if link:
                output["href"] = link
        if tag == "img":
            source = inputs.get("src") or ""
            image = source if RASTER_DATA_URL.fullmatch(source) else self.resolve(source, True)
            if not image:
                return
            output.update(src=image, alt=inputs.get("alt") or "", loading="lazy", decoding="async")
            for key in ("width", "height"):
                value = inputs.get(key)
                if value and value.isascii() and value.isdigit() and len(value) <= 5:
                    output[key] = value
        element = "div" if tag == "main" else tag
        attributes = "".join(f' {name}="{escape(value)}"' for name, value in output.items())
        self.content.append(f"<{element}{attributes}>")
        if tag not in VOID:
            self.open_tags.append((tag, element))

    def handle_endtag(self, tag):
        if self.ignored:
            if self.ignored == tag:
                self.ignored = None
            return
        if any(original == tag for original, _ in self.open_tags):
            while self.open_tags:
                original, element = self.open_tags.pop()
                self.content.append(f"</{element}>")
                if original == tag:
                    break

    def handle_data(self, data):
        if not self.ignored:
            self.content.append(escape(data))

    def result(self) -> str:
        self.close()
        for _, tag in reversed(self.open_tags):
            self.content.append(f"</{tag}>")
        return "".join(self.content).strip()


def read_edition(path: Path, resolve: Callable[[str, bool], str | None]) -> str:
    parser = EditionContent(resolve)
    parser.feed(path.read_text(encoding="utf-8-sig"))
    return parser.result()
