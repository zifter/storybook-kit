"""Library of local Storybook Kit books: list, book workspace, materials and text edits."""

import json
import os
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path, PurePosixPath
from posixpath import normpath
from string import Template
from urllib.parse import quote, unquote, urlsplit

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from .contact_sheet import RASTER_DATA_URL, read_contact_sheet
from .edition import read_edition
from .markdown import paragraph_spans, render_markdown, render_plain_text, text_lines
from .workspace import (
    EDITABLE,
    NewComment,
    TextEdit,
    TitleEdit,
    add_comment,
    lock_workspace,
    read_comments,
    save_text,
    text_snapshot,
    write_json,
)

LIBRARY_ENV = "STORYBOOK_STUDIO_LIBRARY"
STATIC = Path(__file__).with_name("static")
router = APIRouter()
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# BCP 47 tag in canonical case, as in the Kit's project_files.py.
LANGUAGE = re.compile(
    r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?"
    r"(?:-(?:[a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*"
)
IMAGES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
ARTIFACTS = {
    "preview": ("Reading", {".html": "text/html"}),
    "manuscript": ("Manuscript", {".md": "text/markdown", ".txt": "text/plain"}),
    "brief": ("Brief", {".md": "text/markdown"}),
    "characters": ("Characters", {".json": "application/json"}),
    "artbook_board": ("Art book", {".json": "application/json"}),
    "artbook": ("Art book", {".md": "text/markdown", ".html": "text/html"}),
    "references": ("References", {".md": "text/markdown"}),
    "contact_sheet": ("Illustrations", {".html": "text/html"}),
    "cover": ("Cover", IMAGES),
}
# Read when present and valid; a missing or broken file never hides the book.
OPTIONAL_ARTIFACTS = {
    "edition": {".json": "application/json"},
    "render_inventory": {".json": "application/json"},
}
PROJECT_MEDIA = {
    ".md": "text/markdown",
    ".txt": "text/plain",
    ".html": "text/html",
    **IMAGES,
}


def library_root() -> Path:
    return Path(os.environ.get(LIBRARY_ENV, "library")).resolve()


def project_file(folder: Path, relative: object) -> Path:
    if not isinstance(relative, str) or not relative.strip() or "\\" in relative:
        raise ValueError("Expected a relative file path")
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("The file must be inside the book folder")
    candidate = (folder / path).resolve()
    if not candidate.is_relative_to(folder) or not candidate.is_file():
        raise ValueError(f"File not available: {relative}")
    return candidate


def read_manifest(root: Path, slug: str) -> dict:
    folder = root / slug
    if not SLUG.fullmatch(slug) or folder.is_symlink() or not folder.is_dir():
        raise LookupError("Book not found")
    manifest = json.loads(project_file(folder, "project.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int:
        raise ValueError("Expected a project schema_version")
    if manifest["schema_version"] != 1 or manifest.get("id") != slug:
        raise ValueError("Unsupported schema_version or the project ID differs from the folder")
    return manifest


def read_project(root: Path, slug: str) -> tuple[str, dict[str, Path]]:
    manifest = read_manifest(root, slug)
    folder = (root / slug).resolve()
    title = manifest.get("title")
    artifacts = manifest.get("artifacts", {})
    if not isinstance(title, str) or not title.strip() or not isinstance(artifacts, dict):
        raise ValueError("Expected a title and an artifacts object")
    files = {}
    for key in ARTIFACTS.keys() & artifacts.keys():
        path = project_file(folder, artifacts[key])
        if path.suffix.lower() not in ARTIFACTS[key][1]:
            raise ValueError(f"Unsupported file format: {key}")
        files[key] = path
    for key, types in OPTIONAL_ARTIFACTS.items():
        try:
            path = project_file(folder, artifacts.get(key))
        except (OSError, ValueError):
            continue
        if path.suffix.lower() in types:
            files[key] = path
    return title.strip(), files


@dataclass
class Language:
    """One language of a book: the primary one or an entry of `translations`."""

    tag: str
    title: str
    primary: bool
    manuscript: Path | None
    reading: Path | None


def edition_html(folder: Path, edition: Path | None) -> Path | None:
    """The reading HTML named by an external-assets edition.json, if it exists."""
    if edition is None:
        return None
    try:
        data = json.loads(edition.read_text(encoding="utf-8"))
        html = data.get("html") if isinstance(data, dict) else None
        relative = (edition.parent.relative_to(folder) / str(html)).as_posix()
        path = project_file(folder, relative) if isinstance(html, str) else None
    except (OSError, ValueError, TypeError):
        return None
    return path if path and path.suffix.lower() == ".html" else None


def book_languages(root: Path, slug: str, files: dict[str, Path]) -> list[Language]:
    """The primary language first, then every valid translation in manifest order."""
    manifest = read_manifest(root, slug)
    folder = (root / slug).resolve()
    primary_tag = manifest.get("language") if isinstance(manifest.get("language"), str) else ""
    languages = [
        Language(
            tag=primary_tag,
            title=str(manifest.get("title", "")).strip(),
            primary=True,
            manuscript=files.get("manuscript"),
            reading=files.get("preview") or edition_html(folder, files.get("edition")),
        )
    ]
    entries = manifest.get("translations", [])
    if not isinstance(entries, list):
        return languages
    seen = {primary_tag}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        tag = entry.get("language")
        if not isinstance(tag, str) or not LANGUAGE.fullmatch(tag) or tag in seen:
            continue
        seen.add(tag)

        def optional(key: str, types: set[str]) -> Path | None:
            try:
                path = project_file(folder, entry.get(key))
            except (OSError, ValueError):
                return None
            return path if path.suffix.lower() in types else None

        title = entry.get("title")
        languages.append(
            Language(
                tag=tag,
                title=title.strip() if isinstance(title, str) and title.strip() else tag,
                primary=False,
                manuscript=optional("manuscript", {".md", ".txt"}),
                reading=edition_html(folder, optional("edition", {".json"})),
            )
        )
    return languages


def pick_language(languages: list[Language], lang: str | None) -> Language:
    if not lang:
        return languages[0]
    for language in languages:
        if language.tag == lang:
            return language
    raise HTTPException(404, f"No language {lang!r} in this book")


def language_switch(languages: list[Language], current: Language, url: str, available) -> str:
    """Links to the same view in each language that has content for it."""
    options = [language for language in languages if available(language)]
    if len(options) < 2:
        return ""
    links = []
    for language in options:
        label = escape(language.tag or "original")
        href = url if language.primary else f"{url}?lang={quote(language.tag)}"
        active = ' aria-current="true"' if language is current else ""
        title = escape(language.title, quote=True)
        links.append(
            f'<a href="{href}" hreflang="{escape(language.tag)}" title="{title}"{active}>'
            f"{label}</a>"
        )
    return '<nav class="language-switch" aria-label="Language">' + "".join(links) + "</nav>"


def page(title: str, content: str) -> HTMLResponse:
    template = (STATIC / "storybook.html").read_text(encoding="utf-8")
    return HTMLResponse(
        Template(template).substitute(title=escape(title), content=content),
        headers={"Cache-Control": "no-store"},
    )


def book_card(slug: str, title: str, files: dict[str, Path], tags: list[str]) -> str:
    location = f"/storybook/{slug}"
    image = f'<img src="{location}/files/cover" alt="" loading="lazy">' if "cover" in files else ""
    status = "Ready to read" if "preview" in files or "edition" in files else "In progress"
    languages = (
        f'<p class="card-languages">{escape(" · ".join(tags))}</p>' if len(tags) > 1 else ""
    )
    return (
        f'<a class="card" href="{location}">{image}'
        f"<div><h2>{escape(title)}</h2><p>{status}</p>{languages}</div></a>"
    )


@router.get("/storybook", response_class=HTMLResponse, include_in_schema=False)
@router.get("/", response_class=HTMLResponse)
def library():
    root = library_root()
    books = []
    errors = []
    if root.is_dir():
        for folder in sorted(root.iterdir()):
            if folder.is_symlink() or not folder.is_dir():
                continue
            if not (folder / "project.json").is_file():
                continue
            try:
                title, files = read_project(root, folder.name)
                tags = [lang.tag for lang in book_languages(root, folder.name, files) if lang.tag]
            except (LookupError, OSError, ValueError, RuntimeError) as error:
                errors.append(f"<li>{escape(folder.name)} — {escape(str(error))}</li>")
                continue
            books.append((title, folder.name, files, tags))
    books.sort(key=lambda book: (book[0].casefold(), book[1]))
    content = "<h1>Library</h1>"
    if books:
        content += (
            '<div class="grid">'
            + "".join(book_card(slug, title, files, tags) for title, slug, files, tags in books)
            + "</div>"
        )
    else:
        content += (
            f"<p>No books yet in <code>{escape(str(root))}</code>. "
            "Add a book folder with a project.json to the library.</p>"
        )
    if errors:
        content += "<h2>Could not open</h2><ul>" + "".join(errors) + "</ul>"
    return page("Library", content)


def has_reading(files: dict[str, Path]) -> bool:
    return "preview" in files or "edition" in files


def section_url(slug: str, key: str, files: dict[str, Path]) -> str:
    location = f"/storybook/{slug}"
    if key == "overview":
        return location
    if key in {"characters", "scenes"}:
        return f"{location}/{key}"
    if key in {"preview", "contact_sheet"}:
        return f"{location}/view/{key}"
    if key == "artbook" and "artbook_board" in files:
        return location + "/artbook"
    return f"{location}/files/{key}"


ARTBOOK_SECTIONS = {
    "style": ("Styles", "Style options"),
    "character": ("Characters", "Characters"),
    "scene": ("Scenes", "Scene studies"),
}


def artbook_links(slug: str, files: dict[str, Path]) -> list[tuple[str, str, str]]:
    url = f"/storybook/{slug}/artbook"
    if "artbook_board" not in files:
        return (
            [("artbook", "Guidelines", f"/storybook/{slug}/files/artbook")]
            if "artbook" in files
            else []
        )
    links = [("artbook", "Art book overview", url)]
    try:
        board = json.loads(files["artbook_board"].read_text(encoding="utf-8"))
        items = board.get("items", []) if isinstance(board, dict) else []
        kinds = {
            item["kind"]
            for item in items
            if isinstance(item, dict) and isinstance(item.get("kind"), str)
        }
    except (OSError, ValueError, TypeError):
        kinds = set()
    links.extend(
        (f"artbook-{kind}", label, f"{url}#artbook-{kind}")
        for kind, (label, _) in ARTBOOK_SECTIONS.items()
        if kind in kinds
    )
    if "artbook" in files:
        links.append(("artbook-guidelines", "Guidelines", f"/storybook/{slug}/files/artbook"))
    return links


def has_scenes(folder: Path, files: dict[str, Path]) -> bool:
    return (
        "render_inventory" in files
        or (folder / "scenes").is_dir()
        or (folder / "renders").is_dir()
    )


def book_navigation(slug: str, title: str, files: dict[str, Path], current: str) -> str:
    location = f"/storybook/{slug}"
    folder = library_root() / slug

    def leaf(key: str, label: str, href: str) -> str:
        active = ' aria-current="page"' if key == current else ""
        return f'<li><a href="{href}" data-node="{key}"{active}>{label}</a></li>'

    edition = []
    if has_reading(files):
        edition.append(("preview", "Reading", section_url(slug, "preview", files)))
    if "contact_sheet" in files:
        edition.append(("contact_sheet", "Illustrations", section_url(slug, "contact_sheet", files)))
    illustrations = (
        [("scenes", "Render variants", f"{location}/scenes")] if has_scenes(folder, files) else []
    )
    groups = (
        (
            "text",
            "Text",
            [
                (key, label, section_url(slug, key, files))
                for key, label in (("brief", "Brief"), ("manuscript", "Manuscript"))
                if key in files
            ],
        ),
        (
            "artbook",
            "Art book",
            artbook_links(slug, files)
            + (
                [("references", "References", f"{location}/files/references")]
                if "references" in files
                else []
            ),
        ),
        ("renders", "Illustrations", illustrations),
        ("edition", "Edition", edition),
    )
    branches = []
    for id, label, links in groups:
        if links:
            opened = (
                " open"
                if current == "overview" or any(key == current for key, _, _ in links)
                else ""
            )
            children = "".join(leaf(key, text, href) for key, text, href in links)
            branches.append(
                f'<li><details data-branch="{id}"{opened}><summary>{label}</summary>'
                f"<ul>{children}</ul></details></li>"
            )
    return (
        f'<aside class="book-sidebar"><details class="book-tree" data-book="{slug}" open>'
        '<summary>Book sections</summary><nav aria-label="Book sections">'
        '<a class="book-tree-back" href="/">← Library</a>'
        f'<p class="book-tree-title">{escape(title)}</p><ul class="book-tree-root">'
        + leaf("overview", "Book overview", location)
        + (
            leaf("characters", "Characters", f"{location}/characters")
            if "characters" in files
            else ""
        )
        + "".join(branches)
        + "</ul></nav></details></aside>"
    )


def book_page(
    slug: str,
    title: str,
    files: dict[str, Path],
    current: str,
    heading: str,
    content: str,
    *,
    artifact: str = "project.json",
    editable: str = "",
    lang: str = "",
    workspace: bool = True,
) -> HTMLResponse:
    attributes = (
        f'data-artifact="{escape(artifact)}" data-editable="{editable}" '
        f'data-lang="{escape(lang)}"'
    )
    return page(
        heading,
        '<div class="book-layout">'
        + book_navigation(slug, title, files, current)
        + f'<div class="book-content" id="book-content" {attributes}>{content}</div></div>'
        + '<script src="/static/book-navigation.js" defer></script>'
        + ('<script src="/static/book-workspace.js" defer></script>' if workspace else ""),
    )


@router.get("/storybook/{slug}", response_class=HTMLResponse)
def book(slug: str):
    root = library_root()
    title, files = read_project(root, slug)
    location = f"/storybook/{slug}"
    ready = has_reading(files)
    cover = (
        f'<img class="book-cover" src="{location}/files/cover" alt="">' if "cover" in files else ""
    )
    actions = []
    if ready:
        actions.append(
            f'<a class="studio-action primary" href="{section_url(slug, "preview", files)}">'
            "Read the book</a>"
        )
    if "artbook" in files or "artbook_board" in files:
        action = "studio-action" if ready else "studio-action primary"
        actions.append(
            f'<a class="{action}" href="{section_url(slug, "artbook", files)}">Open the art book</a>'
        )
    if has_scenes(root / slug, files):
        actions.append(f'<a class="studio-action" href="{location}/scenes">Render variants</a>')
    status = "" if ready else "<p>In progress</p>"
    if not files:
        status = "<p>No book materials yet.</p>"
    languages = book_languages(root, slug, files)
    if len(languages) > 1:
        status += (
            '<p class="book-languages">Languages: '
            + ", ".join(
                escape(f"{language.tag} — {language.title}" if language.tag else language.title)
                for language in languages
            )
            + "</p>"
        )
    return book_page(
        slug,
        title,
        files,
        "overview",
        title,
        f'<section class="book-overview"><div><h1>{escape(title)}</h1>{status}'
        + ('<div class="book-actions">' + "".join(actions) + "</div>" if actions else "")
        + f"</div>{cover}</section>",
    )


@router.get("/storybook/{slug}/view/{key}", response_class=HTMLResponse)
def edition_view(slug: str, key: str, lang: str | None = None):
    root = library_root()
    title, files = read_project(root, slug)
    folder = (root / slug).resolve()
    if key == "contact_sheet" and key in files:
        material = files[key]
        source = f"/storybook/{slug}/files/{key}"
        source_link = f'<a href="{source}" target="_blank" rel="noopener">Open separately</a>'
        header = f'<div class="edition-heading"><h1>Illustrations</h1>{source_link}</div>'
        return book_page(
            slug,
            title,
            files,
            key,
            f"Illustrations · {title}",
            header + render_gallery(folder, material, slug),
            artifact=material.relative_to(folder).as_posix(),
        )
    if key != "preview" or not has_reading(files):
        raise HTTPException(404, "Material not found")
    languages = book_languages(root, slug, files)
    language = pick_language(languages, lang)
    url = f"/storybook/{slug}/view/preview"
    switch = language_switch(languages, language, url, lambda item: item.reading is not None)
    material = language.reading
    if material is None:
        text = ""
        artifact = "project.json"
        source_link = ""
    else:
        text = read_edition(
            material, lambda target, image: local_link(folder, material, slug, target, image)
        )
        artifact = material.relative_to(folder).as_posix()
        source_link = (
            f'<a href="/storybook/{slug}/materials/{quote(artifact)}?raw=1" target="_blank" '
            'rel="noopener">Open separately</a>'
        )
    fallback = "<h1>Reading</h1><p>This edition has no text yet.</p>"
    header = f'<div class="edition-actions">{switch}{source_link}</div>'
    tag = f' lang="{escape(language.tag)}"' if language.tag else ""
    content = f'<article class="edition-reading"{tag}>{text or fallback}</article>'
    return book_page(
        slug,
        title,
        files,
        key,
        f"Reading · {language.title or title}",
        header + content,
        artifact=artifact,
        lang="" if language.primary else language.tag,
    )


def render_gallery(folder: Path, sheet: Path, slug: str) -> str:
    figures = []
    for card in read_contact_sheet(sheet):
        src = (
            card.source
            if RASTER_DATA_URL.fullmatch(card.source)
            else local_link(folder, sheet, slug, card.source, image=True)
        )
        if src:
            match = re.match(r"^(S[0-9]+)\b", card.caption)
            scene = f' data-scene="{match[1]}"' if match else ""
            variants = (
                f' <a class="scene-variants-link" href="/storybook/{slug}/scenes/{match[1]}">'
                "Variants</a>"
                if match
                else ""
            )
            figures.append(
                f'<figure{scene}><img src="{escape(src, quote=True)}" alt="{escape(card.alt)}" '
                f'loading="lazy" decoding="async"><figcaption>{escape(card.caption)}{variants}'
                "</figcaption></figure>"
            )
    if not figures:
        return "<p>The contact sheet has no available illustrations yet.</p>"
    return '<div class="edition-gallery">' + "".join(figures) + "</div>"


def local_link(folder: Path, source: Path, slug: str, target: str, image: bool) -> str | None:
    try:
        url = urlsplit(target)
        if url.scheme or url.netloc:
            return target if not image and url.scheme in {"http", "https", "mailto"} else None
        if not url.path or url.path.startswith("/"):
            return None
        relative = normpath((source.parent.relative_to(folder) / unquote(url.path)).as_posix())
        path = project_file(folder, relative)
    except (OSError, ValueError, RuntimeError):
        return None

    media = PROJECT_MEDIA.get(path.suffix.lower())
    if not media or (image and not media.startswith("image/")):
        return None
    fragment = url.fragment
    if fragment and media == "text/markdown":
        fragment = "doc-" + fragment
    tail = "#" + fragment if fragment else ""
    return f"/storybook/{slug}/materials/{quote(relative)}{tail}"


def file_response(path: Path, media_type: str) -> FileResponse:
    return FileResponse(
        path,
        media_type=media_type,
        headers={
            "Cache-Control": "no-cache" if media_type.startswith("image/") else "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": (
                "sandbox; default-src 'none'; img-src data:; style-src 'unsafe-inline'"
            ),
        },
    )


def material_response(
    slug: str,
    path: Path,
    media_type: str,
    label: str,
    title: str,
    files: dict[str, Path],
    key: str,
    *,
    switch: str = "",
    lang: str = "",
):
    if path.suffix.lower() in {".md", ".txt"}:
        folder = (library_root() / slug).resolve()
        snapshot = text_snapshot(path)
        source = snapshot["text"]
        document_title, html = (
            render_markdown(
                source, lambda target, image: local_link(folder, path, slug, target, image)
            )
            if path.suffix.lower() == ".md"
            else (None, render_plain_text(source))
        )
        current = "artbook-guidelines" if key == "artbook" and "artbook_board" in files else key
        back = ""
        if "characters" in files and path.relative_to(folder).parts[0] == "characters":
            current = "characters"
            back = (
                f'<a class="character-back" href="{section_url(slug, current, files)}">'
                "← All characters</a>"
            )
        tag = f' lang="{escape(lang)}"' if lang else ""
        return book_page(
            slug,
            title,
            files,
            current,
            document_title or label,
            back
            + switch
            + f'<article class="project-document"{tag} data-revision="{snapshot["revision"]}">'
            + f"{html}</article>",
            artifact=path.relative_to(folder).as_posix(),
            editable=key if key in EDITABLE else "",
            lang=lang,
        )
    return file_response(path, media_type)


@router.get("/storybook/{slug}/files/{key}")
def artifact(slug: str, key: str, lang: str | None = None):
    root = library_root()
    title, files = read_project(root, slug)
    if key == "manuscript" and key in files:
        languages = book_languages(root, slug, files)
        language = pick_language(languages, lang)
        url = f"/storybook/{slug}/files/manuscript"
        switch = language_switch(
            languages, language, url, lambda item: item.manuscript is not None
        )
        if language.manuscript is None:
            raise HTTPException(404, f"No manuscript in {language.tag}")
        path = language.manuscript
        media = ARTIFACTS[key][1].get(path.suffix.lower(), "text/plain")
        return material_response(
            slug,
            path,
            media,
            "Manuscript",
            title,
            files,
            key,
            switch=switch,
            lang="" if language.primary else language.tag,
        )
    if key not in files or key not in ARTIFACTS:
        raise HTTPException(404, "Material not found")
    if key == "characters":
        return RedirectResponse(section_url(slug, key, files))
    path = files[key]
    label, types = ARTIFACTS[key]
    return material_response(slug, path, types[path.suffix.lower()], label, title, files, key)


@router.get("/storybook/{slug}/materials/{relative:path}")
def linked_material(slug: str, relative: str, raw: bool = False):
    root = library_root()
    title, files = read_project(root, slug)
    try:
        path = project_file((root / slug).resolve(), relative)
    except (OSError, ValueError, RuntimeError):
        raise HTTPException(404, "Material not found") from None
    media_type = PROJECT_MEDIA.get(path.suffix.lower())
    if not media_type:
        raise HTTPException(404, "Material not found")
    if raw:
        return file_response(path, media_type)
    current = next((key for key, file in files.items() if file == path), "")
    return material_response(slug, path, media_type, path.stem, title, files, current)


def manifest_pointer(key: str, lang: str | None):
    """Return a function that points the manifest's `key` (or a translation's) to a file."""

    def update(manifest: dict, relative: str) -> None:
        if not lang:
            manifest["artifacts"][key] = relative
            return
        for entry in manifest.get("translations", []):
            if isinstance(entry, dict) and entry.get("language") == lang:
                entry[key] = relative
                return
        raise LookupError(f"No translation {lang!r}")

    return update


def writable_text(slug: str, key: str, root: Path, lang: str | None = None) -> Path:
    _, files = read_project(root, slug)
    if lang:
        if key != "manuscript":
            raise HTTPException(404, "Only the manuscript has translations")
        path = pick_language(book_languages(root, slug, files), lang).manuscript
    else:
        path = files.get(key)
    if key not in EDITABLE or not path or path.suffix.lower() not in {".md", ".txt"}:
        raise HTTPException(404, "No text to edit")
    return path


def text_url(slug: str, key: str, lang: str | None) -> str:
    return f"/storybook/{slug}/files/{key}" + (f"?lang={quote(lang)}" if lang else "")


@router.get("/storybook/{slug}/workspace/comments")
def workspace_comments(slug: str):
    root = library_root()
    read_project(root, slug)
    return {"comments": read_comments(root / slug)}


def commentable(folder: Path, path: Path, files: dict[str, Path]) -> bool:
    relative = path.relative_to(folder).as_posix()
    return (
        path == folder / "project.json"
        or path == files.get("artbook_board")
        or path.suffix.lower() in PROJECT_MEDIA
        or re.fullmatch(r"renders/[a-z0-9]+(?:-[a-z0-9]+)*/attempts/v[0-9]+\.json", relative)
        is not None
    )


@router.post("/storybook/{slug}/workspace/comments", status_code=201)
def workspace_add_comment(slug: str, payload: NewComment):
    root = library_root()
    _, files = read_project(root, slug)
    folder = (root / slug).resolve()
    path = project_file(folder, payload.artifact)
    if not commentable(folder, path, files):
        raise ValueError("Comments are not supported for this material")
    if payload.anchor and path.suffix.lower() not in {".md", ".txt", ".html"}:
        raise ValueError("A quote can only be attached to text")
    return add_comment(folder, payload, path)


@router.get("/storybook/{slug}/workspace/text/{key}")
def workspace_text(slug: str, key: str, lang: str | None = None):
    return text_snapshot(writable_text(slug, key, library_root(), lang))


@router.put("/storybook/{slug}/workspace/text/{key}")
def workspace_save_text(slug: str, key: str, payload: TextEdit, lang: str | None = None):
    root = library_root()
    read_project(root, slug)
    folder = (root / slug).resolve()
    with lock_workspace(folder):
        path = writable_text(slug, key, root, lang)
        saved = save_text(folder, path, manifest_pointer(key, lang), payload)
    return {"path": saved.relative_to(folder).as_posix(), "url": text_url(slug, key, lang)}


def paragraph_snapshot(path: Path, line: int, revision: str) -> tuple[list[str], int]:
    snapshot = text_snapshot(path)
    if snapshot["revision"] != revision:
        raise HTTPException(409, "The text has changed. Open the current version.")
    source = snapshot["text"]
    end = paragraph_spans(source, path.suffix.lower() == ".md").get(line)
    if end is None:
        raise HTTPException(404, "Paragraph not found")
    return text_lines(source), end


@router.get("/storybook/{slug}/workspace/text/{key}/paragraph/{line}")
def workspace_paragraph(slug: str, key: str, line: int, revision: str, lang: str | None = None):
    path = writable_text(slug, key, library_root(), lang)
    lines, end = paragraph_snapshot(path, line, revision)
    return {"text": "".join(lines[line:end]).rstrip("\r\n")}


@router.put("/storybook/{slug}/workspace/text/{key}/paragraph/{line}")
def workspace_save_paragraph(
    slug: str, key: str, line: int, payload: TextEdit, lang: str | None = None
):
    root = library_root()
    read_project(root, slug)
    folder = (root / slug).resolve()
    with lock_workspace(folder):
        path = writable_text(slug, key, root, lang)
        lines, end = paragraph_snapshot(path, line, payload.expected_revision)
        before = "".join(lines[line:end])
        trailing = before[len(before.rstrip("\r\n")) :]
        newline = re.search(r"\r\n|\r|\n", before)
        replacement = re.sub(
            r"\r\n|\r|\n", newline[0] if newline else "\n", payload.text.rstrip("\r\n")
        )
        updated = "".join(lines[:line]) + replacement + trailing + "".join(lines[end:])
        markdown = path.suffix.lower() == ".md"
        if paragraph_spans(updated, markdown).get(line) != line + len(text_lines(replacement)):
            raise HTTPException(422, "The field must contain exactly one paragraph.")
        revised = TextEdit(expected_revision=payload.expected_revision, text=updated)
        save_text(folder, path, manifest_pointer(key, lang), revised)
    return {"url": text_url(slug, key, lang)}


@router.put("/storybook/{slug}/workspace/title")
def workspace_save_title(slug: str, payload: TitleEdit):
    root = library_root()
    read_project(root, slug)
    folder = (root / slug).resolve()
    new_title = payload.title.strip()
    if not new_title:
        raise ValueError("Enter the book title")
    with lock_workspace(folder):
        current, _ = read_project(root, slug)
        path = folder / "project.json"
        if current == new_title:
            return {"title": current}
        if current != payload.expected_title:
            raise HTTPException(409, "The title has already changed. Open the current version.")
        if path.is_symlink():
            raise ValueError("The manifest must be inside the book folder")
        project = json.loads(path.read_text(encoding="utf-8"))
        project["title"] = new_title
        write_json(path, project)
    return {"title": new_title}
