"""Render project Markdown and route its links through Studio."""

import re
from collections import Counter
from collections.abc import Callable
from html import escape
from urllib.parse import quote, unquote

from markdown_it import MarkdownIt
from markdown_it.token import Token


def open_table(renderer, tokens, index, options, env):
    return (
        '<div class="table-scroll" tabindex="0" role="region" aria-label="Table">'
        + renderer.renderToken(tokens, index, options, env)
    )


def close_table(renderer, tokens, index, options, env):
    return renderer.renderToken(tokens, index, options, env) + "</div>\n"


parser = MarkdownIt("js-default")
parser.add_render_rule("table_open", open_table)
parser.add_render_rule("table_close", close_table)


def editable_paragraphs(tokens: list[Token]) -> list[Token]:
    """Top-level paragraphs and the paragraphs of list items (a brief's `- **Field:** value`
    lines), but not quotes or tables. A tight list hides its paragraphs; they are shown
    so each item can carry its edit control."""
    found = []
    quotes = 0
    for index, token in enumerate(tokens):
        if token.type == "blockquote_open":
            quotes += 1
        elif token.type == "blockquote_close":
            quotes -= 1
        elif token.type == "paragraph_open" and not quotes and token.map:
            in_list = token.level > 0 and index and tokens[index - 1].type == "list_item_open"
            if token.level == 0 or in_list:
                found.append(token)
    return found


def show_list_paragraphs(tokens: list[Token]) -> None:
    for index, token in enumerate(tokens):
        if token.type == "paragraph_open" and token.hidden and index and tokens[index - 1].type == "list_item_open":
            token.hidden = False
            for close in tokens[index + 1:]:
                if close.type == "paragraph_close" and close.level == token.level:
                    close.hidden = False
                    break


def text_lines(source: str) -> list[str]:
    return re.findall(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+$", source)


def plain_paragraphs(lines: list[str]) -> dict[int, int]:
    spans = {}
    start = None
    for index, line in enumerate(lines + [""]):
        if line.strip():
            if start is None:
                start = index
        elif start is not None:
            spans[start] = index
            start = None
    return spans


def paragraph_spans(source: str, markdown: bool) -> dict[int, int]:
    if not markdown:
        return plain_paragraphs(text_lines(source))
    return {token.map[0]: token.map[1] for token in editable_paragraphs(parser.parse(source))}


def render_plain_text(source: str) -> str:
    lines = text_lines(source)
    paragraphs = []
    for start, end in plain_paragraphs(lines).items():
        text = escape("".join(lines[start:end]).rstrip("\r\n"))
        paragraphs.append(f'<p class="plain-paragraph" data-edit-line="{start}">{text}</p>')
    return "".join(paragraphs)


def heading_id(text: str) -> str:
    return re.sub(r"[^\w-]", "", re.sub(r"\s+", "-", text.strip().lower()))


def render_markdown(
    source: str, resolve: Callable[[str, bool], str | None]
) -> tuple[str | None, str]:
    env = {}
    tokens = parser.parse(source, env)
    title = None
    ids: Counter[str] = Counter()
    editable = {id(token) for token in editable_paragraphs(tokens)}
    show_list_paragraphs(tokens)
    for index, token in enumerate(tokens):
        if id(token) in editable:
            token.attrSet("data-edit-line", str(token.map[0]))
        if token.type == "heading_open":
            heading = tokens[index + 1].content
            if token.tag == "h1" and title is None:
                title = heading
            base = heading_id(heading)
            if base:
                slug = base
                while ids[slug]:
                    ids[base] += 1
                    slug = f"{base}-{ids[base] - 1}"
                ids[slug] += 1
                token.attrSet("id", "doc-" + slug)
        for child in token.children or ():
            if child.type not in {"link_open", "image"}:
                continue
            image = child.type == "image"
            attribute = "src" if image else "href"
            target = child.attrGet(attribute)
            if not isinstance(target, str):
                continue
            if image:
                child.attrSet("loading", "lazy")
            if target.startswith("#") and not image:
                target = "#doc-" + quote(heading_id(unquote(target[1:])))
            else:
                target = resolve(target, image)
            if target:
                child.attrSet(attribute, target)
            else:
                child.attrs.pop(attribute, None)
    return title, parser.renderer.render(tokens, parser.options, env)
