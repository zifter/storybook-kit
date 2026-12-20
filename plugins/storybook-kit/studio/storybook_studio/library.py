"""Library of local Storybook Kit books: list, book workspace, materials and text edits."""

import json
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from html import escape
from pathlib import Path, PurePosixPath
from posixpath import normpath
from string import Template
from urllib.parse import quote, unquote, urlsplit

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from . import kit, versions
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
    next_version,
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
    edition: Path | None = None  # the edition.json of an external-assets build
    # A separate self-contained preview that is not part of the edition family the
    # translations read from: shown only as a draft, never as the built edition.
    draft: Path | None = None

    @property
    def query(self) -> str:
        """The `?lang=` suffix of a page in this language ("" for the primary)."""
        return "" if self.primary else f"?lang={quote(self.tag)}"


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
    # One edition family: when an external-assets edition exists, every language reads
    # from it, so switching language never switches to another build.
    family = edition_html(folder, files.get("edition"))
    preview = files.get("preview")
    languages = [
        Language(
            tag=primary_tag,
            title=str(manifest.get("title", "")).strip(),
            primary=True,
            manuscript=files.get("manuscript"),
            reading=family or preview,
            edition=files.get("edition") if family else None,
            draft=preview if family and preview and preview != family else None,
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
        edition = optional("edition", {".json"})
        languages.append(
            Language(
                tag=tag,
                title=title.strip() if isinstance(title, str) and title.strip() else tag,
                primary=False,
                manuscript=optional("manuscript", {".md", ".txt"}),
                reading=edition_html(folder, edition),
                edition=edition,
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


LANGUAGE_NAMES = {
    "ar": "العربية",
    "be": "Беларуская",
    "de": "Deutsch",
    "el": "Ελληνικά",
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "he": "עברית",
    "it": "Italiano",
    "ja": "日本語",
    "pl": "Polski",
    "pt": "Português",
    "ru": "Русский",
    "uk": "Українська",
    "zh": "中文",
}


def language_name(tag: str) -> str:
    """A readable name for a language tag, for labels; the tag itself when unknown."""
    if not tag:
        return "Original language"
    return LANGUAGE_NAMES.get(tag.split("-")[0], tag)


def language_label(language: Language) -> str:
    name = language_name(language.tag)
    return f"{name} ({language.tag})" if language.tag and name != language.tag else name


def language_switch(languages: list[Language], current: Language, url: str, available) -> str:
    """Links to the same view in each language that has content for it.

    The links carry `data-keep-scene`: book-navigation.js adds the scene in view, so
    switching the language keeps the reader's place.
    """
    options = [language for language in languages if available(language)]
    if len(options) < 2:
        return ""
    links = []
    for language in options:
        label = escape(language.tag or "original")
        active = ' aria-current="true"' if language is current else ""
        name = escape(language_label(language), quote=True)
        links.append(
            f'<a href="{url}{language.query}" hreflang="{escape(language.tag)}" '
            f'aria-label="{name}" title="{name}" data-keep-scene{active}>{label}</a>'
        )
    return '<nav class="language-switch" aria-label="Language">' + "".join(links) + "</nav>"


def page(title: str, content: str, skip: str = "studio-main", library: bool = False) -> HTMLResponse:
    """A Studio page. Only the library itself marks the Library link as the current page."""
    template = (STATIC / "storybook.html").read_text(encoding="utf-8")
    current = ' aria-current="page"' if library else ""
    return HTMLResponse(
        Template(template).substitute(
            title=escape(title), content=content, skip=skip, library_current=current
        ),
        headers={"Cache-Control": "no-store"},
    )


STAGE_STEPS = {
    "brief": "confirm the brief",
    "research": "research the setting",
    "plan": "plan the story",
    "write": "check the text",
    "approve": "approve the text",
    "translate": "translations",
    "cast": "approve the cast",
    "illustrate": "illustrate",
}


def next_step(status: dict | None) -> str:
    """One short phrase for the first stage that is not done, from `story_check.py status`."""
    if status is None:
        return "stage unknown"
    for stage in status.get("stages", []):
        if stage.get("status") not in ("done", "n/a", "skipped", "started"):
            return f"{STAGE_STEPS.get(stage['stage'], stage['stage'])} ({stage['status']})"
    return "review the renders and build the edition"


def book_card(
    slug: str, title: str, files: dict[str, Path], tags: list[str], step: str
) -> str:
    location = f"/storybook/{slug}"
    image = ""
    if "cover" in files:
        from .previews import preview_img

        cover = files["cover"].relative_to((library_root() / slug).resolve()).as_posix()
        image = preview_img(slug, cover, "", 640, "(max-width: 560px) 100vw, 320px")
    status = "Edition available" if has_reading(files) else "No edition yet"
    languages = (
        f'<p class="card-languages">{escape(" · ".join(tag.upper() for tag in tags))}</p>'
        if tags
        else ""
    )
    return (
        f'<a class="card" href="{location}">{image}'
        f"<div><h2>{escape(title)}</h2><p>{status}</p>"
        f'<p class="card-next">Next: {escape(step)}</p>{languages}</div></a>'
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
            step = next_step(kit.book_status(folder.resolve()))
            books.append((title, folder.name, files, tags, step))
    books.sort(key=lambda book: (book[0].casefold(), book[1]))
    content = "<h1>Library</h1>"
    if books:
        content += (
            '<div class="grid">'
            + "".join(book_card(slug, title, files, tags, step) for title, slug, files, tags, step in books)
            + "</div>"
        )
    else:
        content += (
            f"<p>No books yet in <code>{escape(str(root))}</code>. "
            "Add a book folder with a project.json to the library.</p>"
        )
    if errors:
        content += "<h2>Could not open</h2><ul>" + "".join(errors) + "</ul>"
    return page("Library", content, library=True)


def has_reading(files: dict[str, Path]) -> bool:
    return "preview" in files or "edition" in files


def section_url(slug: str, key: str, files: dict[str, Path]) -> str:
    location = f"/storybook/{slug}"
    if key == "overview":
        return location
    if key in {"characters", "scenes", "versions"}:
        return f"{location}/{key}"
    if key in {"preview", "contact_sheet"}:
        return f"{location}/view/{key}"
    if key == "artbook" and "artbook_board" in files:
        return location + "/artbook"
    return f"{location}/files/{key}"


# kind: (sidebar label, section heading) on the art book board.
ARTBOOK_SECTIONS = {
    "style": ("Style options", "Style options"),
    "character": ("Character studies", "Character studies"),
    "scene": ("Scene studies", "Scene studies"),
    "place": ("Places", "Places"),
    "prop": ("Props", "Props"),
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


def has_cast(files: dict[str, Path]) -> bool:
    return "characters" in files or "artbook_board" in files


def book_navigation(
    slug: str, title: str, files: dict[str, Path], current: str, lang: str = ""
) -> str:
    """The section tree. Views that exist per language keep `lang` in their links."""
    location = f"/storybook/{slug}"
    folder = library_root() / slug
    query = f"?lang={quote(lang)}" if lang else ""

    def leaf(key: str, label: str, href: str) -> str:
        active = ' aria-current="page"' if key == current else ""
        aware = " data-lang-aware" if key in LANGUAGE_VIEWS else ""
        if key in LANGUAGE_VIEWS:
            href += query
        return f'<li><a href="{href}" data-node="{key}"{aware}{active}>{label}</a></li>'

    edition = []
    if has_reading(files):
        edition.append(("preview", "Built edition", section_url(slug, "preview", files)))
    if "contact_sheet" in files:
        edition.append(("contact_sheet", "Contact sheet", section_url(slug, "contact_sheet", files)))
    illustrations = (
        [("scenes", "Render variants", f"{location}/scenes")] if has_scenes(folder, files) else []
    )
    text = [
        (key, label, section_url(slug, key, files))
        for key, label in (("brief", "Brief"), ("manuscript", "Current manuscript"))
        if key in files
    ]
    if "manuscript" in files:
        text.append(("versions", "Versions and changes", f"{location}/versions"))
    groups = (
        ("text", "Text", text),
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
        + (leaf("characters", "Cast", f"{location}/characters") if has_cast(files) else "")
        + "".join(branches)
        + "</ul></nav></details></aside>"
    )


# Sections that have a page per language: their links keep the language.
LANGUAGE_VIEWS = {"overview", "manuscript", "preview", "versions"}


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
    language_page: bool = False,
    workspace: bool = True,
) -> HTMLResponse:
    """A page of the book workspace. `lang` is the translation shown ("" for the primary);
    `language_page` marks views that exist per language, so the choice is remembered."""
    attributes = (
        f'data-artifact="{escape(artifact)}" data-editable="{editable}" '
        f'data-lang="{escape(lang)}"' + (" data-language-page" if language_page else "")
    )
    return page(
        heading,
        '<div class="book-layout">'
        + book_navigation(slug, title, files, current, lang)
        + f'<div class="book-content" id="book-content" tabindex="-1" {attributes}>'
        + f"{content}</div></div>"
        + '<script src="/static/book-navigation.js" defer></script>'
        + (
            '<script src="/static/drafts.js" defer></script>'
            '<script src="/static/book-workspace.js" defer></script>'
            if workspace
            else ""
        ),
        skip="book-content",
    )


def file_date(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, UTC).date().isoformat()


def scene_links(slug: str, scenes: list[str], lang_query: str, limit: int = 8) -> str:
    shown = scenes[:limit]
    links = ", ".join(
        f'<a href="/storybook/{slug}/versions{lang_query}{"&" if lang_query else "?"}'
        f'from=edition#scene-{scene}">{scene}</a>'
        for scene in shown
    )
    return links + (f" and {len(scenes) - limit} more" if len(scenes) > limit else "")


def drift_note(slug: str, language: Language, fresh: dict) -> str:
    """'N scenes differ' between the current manuscript and the built edition."""
    if fresh["status"] == "differs":
        count = len(fresh["scenes"])
        compare = f"/storybook/{slug}/versions{language.query}" + (
            "&" if language.query else "?"
        ) + "from=edition"
        return (
            '<p class="version-drift" role="note"><strong>'
            f'<a href="{compare}">{count} scene{"s" if count != 1 else ""} differ</a></strong> '
            "between the current manuscript and the built edition: "
            f"{scene_links(slug, fresh['scenes'], language.query)}.</p>"
        )
    if fresh["status"] == "same":
        return '<p class="version-same">The built edition has the same words as the current manuscript.</p>'
    return (
        '<p class="version-unknown">Source unknown: Studio cannot compare the built edition '
        f"with the current manuscript ({escape(fresh.get('reason', ''))}).</p>"
    )


def edition_source(folder: Path, language: Language) -> str | None:
    """The manuscript an edition was built from: its edition.json `source`, else the
    newest version with the same words."""
    if language.edition is not None:
        try:
            source = json.loads(language.edition.read_text(encoding="utf-8")).get("source")
            if isinstance(source, dict) and isinstance(source.get("manuscript"), str):
                return source["manuscript"]
        except (OSError, ValueError, AttributeError):
            pass
    if language.manuscript is None:
        return None
    found = versions.versions(
        folder, language.manuscript, language.tag, language.primary, language.tag
    )
    name = versions.built_version(found, language.reading, language.edition)
    if name is None:
        return None
    return (language.manuscript.parent / name).relative_to(folder).as_posix()


def edition_banner(slug: str, folder: Path, language: Language) -> str:
    material = language.reading
    if material is None:
        return ""
    relative = material.relative_to(folder).as_posix()
    source = edition_source(folder, language)
    built_from = (
        f" · built from <code>{escape(source)}</code>"
        if source
        else " · source version unknown"
    )
    fresh = versions.freshness(language.manuscript, material, language.edition)
    draft = ""
    if language.draft is not None:
        draft_name = language.draft.relative_to(folder).as_posix()
        draft = (
            '<p class="version-draft" role="note">A separate preview, '
            f"<code>{escape(draft_name)}</code> (file date {file_date(language.draft)}), is not part of "
            "this edition. "
            f'<a href="/storybook/{slug}/view/preview?draft=1">Open it as a draft</a>.</p>'
        )
    return (
        '<div class="version-banner" data-kind="built">'
        f'<p><strong>Built edition</strong> · {escape(language_label(language))} · '
        f"<code>{escape(relative)}</code> · file date {file_date(material)}{built_from}</p>"
        + drift_note(slug, language, fresh)
        + draft
        + "</div>"
    )


def draft_banner(slug: str, folder: Path, draft: Path) -> str:
    relative = draft.relative_to(folder).as_posix()
    return (
        '<div class="version-banner" data-kind="draft">'
        f"<p><strong>Draft preview</strong> · <code>{escape(relative)}</code> · file date {file_date(draft)}"
        " · not the built edition the languages share.</p>"
        f'<p><a href="/storybook/{slug}/view/preview">Back to the built edition</a></p></div>'
    )


@router.get("/storybook/{slug}/view/{key}", response_class=HTMLResponse)
def edition_view(slug: str, key: str, lang: str | None = None, draft: bool = False):
    root = library_root()
    title, files = read_project(root, slug)
    folder = (root / slug).resolve()
    if key == "contact_sheet" and key in files:
        material = files[key]
        relative = material.relative_to(folder).as_posix()
        source = f"/storybook/{slug}/materials/{quote(relative)}?raw=1"
        source_link = f'<a href="{source}" target="_blank" rel="noopener">Open the sheet file</a>'
        header = f'<div class="edition-heading"><h1>Contact sheet</h1>{source_link}</div>'
        return book_page(
            slug,
            title,
            files,
            key,
            f"Contact sheet · {title}",
            header + render_gallery(folder, material, slug, files),
            artifact=relative,
        )
    if key != "preview" or not has_reading(files):
        raise HTTPException(404, "Material not found")
    languages = book_languages(root, slug, files)
    language = pick_language(languages, lang)
    if draft:
        if language.draft is None:
            raise HTTPException(404, "This book has no separate draft preview")
        material = language.draft
        text = read_edition(material, lambda target, image: local_link(folder, material, slug, target, image, {}))
        return book_page(
            slug,
            title,
            files,
            key,
            f"Draft preview · {title}",
            draft_banner(slug, folder, material)
            + f'<article class="edition-reading">{text}</article>',
            artifact=material.relative_to(folder).as_posix(),
        )
    url = f"/storybook/{slug}/view/preview"
    switch = language_switch(languages, language, url, lambda item: item.reading is not None)
    material = language.reading
    if material is None:
        text = ""
        artifact = "project.json"
        source_link = ""
    else:
        routes = {item.reading: f"{url}{item.query}" for item in languages if item.reading}
        text = read_edition(
            material,
            lambda target, image: local_link(folder, material, slug, target, image, routes),
        )
        artifact = material.relative_to(folder).as_posix()
        source_link = (
            f'<a href="{url}/standalone{language.query}" target="_blank" rel="noopener">'
            "Open separately</a>"
            f'<a href="/storybook/{slug}/materials/{quote(artifact)}?raw=1" target="_blank" '
            'rel="noopener">Original HTML file</a>'
        )
    fallback = "<h1>Reading</h1><p>This edition has no text yet.</p>"
    current = (
        f'<a href="/storybook/{slug}/files/manuscript{language.query}" data-keep-scene>'
        "Review current text</a>"
        if language.manuscript
        else ""
    )
    header = (
        f'<div class="view-bar">{switch}{current}<span class="edition-actions">{source_link}'
        "</span></div>" + edition_banner(slug, folder, language)
    )
    tag = f' lang="{escape(language.tag)}"' if language.tag else ""
    content = f'<article class="edition-reading"{tag}>{text or fallback}</article>'
    return book_page(
        slug,
        title,
        files,
        key,
        f"Built edition · {language.title or title}",
        header + content,
        artifact=artifact,
        lang="" if language.primary else language.tag,
        language_page=True,
    )


STANDALONE_STYLE = """
*{box-sizing:border-box}body{margin:0;background:#fffdf7;color:#242f2c;
font:clamp(1.05rem,2.2vw,1.2rem)/1.7 Georgia,serif}
.bar{display:flex;flex-wrap:wrap;gap:.4rem 1rem;align-items:center;padding:.6rem 1rem;
border-bottom:1px solid #d5d9cd;background:#f7f4ec;font:.95rem/1.4 system-ui,sans-serif}
.bar a{color:#215242}.bar a[aria-current]{font-weight:650}
article{width:min(46rem,100% - 2rem);margin:1.5rem auto 4rem;overflow-wrap:anywhere}
img{display:block;max-width:100%;height:auto;margin-inline:auto}
.edition-cover img{max-height:85vh;width:auto}
h1,h2{line-height:1.15}nav ol{columns:2;font:1rem/1.7 system-ui,sans-serif}
@media(max-width:560px){nav ol{columns:1}}
figure{margin:1.5rem 0}section{padding-block:1rem;border-bottom:1px solid #e4e2d8}
"""


@router.get("/storybook/{slug}/view/preview/standalone", response_class=HTMLResponse)
def standalone_edition(slug: str, lang: str | None = None):
    """The built edition outside Studio's layout, with its separate image files resolved
    through Studio, so an external-assets edition shows every image."""
    root = library_root()
    title, files = read_project(root, slug)
    folder = (root / slug).resolve()
    if not has_reading(files):
        raise HTTPException(404, "Material not found")
    languages = book_languages(root, slug, files)
    language = pick_language(languages, lang)
    material = language.reading
    if material is None:
        raise HTTPException(404, f"No built edition in {language.tag}")
    url = f"/storybook/{slug}/view/preview/standalone"
    routes = {item.reading: f"{url}{item.query}" for item in languages if item.reading}
    text = read_edition(
        material, lambda target, image: local_link(folder, material, slug, target, image, routes)
    )
    links = "".join(
        f'<a href="{url}{item.query}" hreflang="{escape(item.tag)}" data-keep-scene'
        + (' aria-current="true"' if item is language else "")
        + f">{escape(language_label(item))}</a>"
        for item in languages
        if item.reading is not None and len(languages) > 1
    )
    tag = escape(language.tag or "en")
    body = (
        f'<!doctype html><html lang="{tag}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(language.title or title)}</title><style>{STANDALONE_STYLE}</style>"
        '</head><body><div class="bar">'
        f'<a href="/storybook/{slug}/view/preview{language.query}">← Back to Studio</a>'
        f"<span>Built edition · <code>{escape(material.relative_to(folder).as_posix())}</code>"
        f"</span>{links}</div>"
        f'<article class="edition-reading">{text}</article></body></html>'
    )
    return HTMLResponse(
        body,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": (
                "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; "
                "base-uri 'none'; form-action 'none'"
            ),
        },
    )


def selected_scenes(folder: Path, files: dict[str, Path]) -> list[tuple[str, str]] | None:
    """(scene, image) selected in the render inventory, in reading order; None if unreadable."""
    from .variants import image_path, inventory, scene_order, selection

    try:
        data = inventory(folder, files)
        found = []
        for scene in scene_order(folder, files, data):
            chosen = selection(data, scene)
            image = image_path(folder, chosen.get("image")) if chosen else None
            if image:
                found.append((scene, image))
        return found
    except (OSError, ValueError, LookupError):
        return None


def render_gallery(folder: Path, sheet: Path, slug: str, files: dict[str, Path]) -> str:
    """The selected scenes in reading order, then the contact sheet file itself."""
    from .previews import preview_img

    selected = selected_scenes(folder, files)
    parts = []
    if selected:
        figures = "".join(
            f'<figure data-scene="{scene}"><a href="/storybook/{slug}/scenes/{scene}">'
            + preview_img(slug, image, f"{scene}, selected", 640, "(max-width: 560px) 100vw, 320px")
            + f"</a><figcaption>{scene} "
            f'<a class="scene-variants-link" href="/storybook/{slug}/scenes/{scene}">Variants</a>'
            "</figcaption></figure>"
            for scene, image in selected
        )
        parts.append(
            "<h2>Selected scenes in reading order</h2>"
            "<p>The images the next <code>build_edition.py</code> uses, from the render "
            "inventory.</p>"
            f'<div class="edition-gallery">{figures}</div>'
        )
    elif selected is not None:
        parts.append(
            "<p>No selections yet: the render inventory has no selected scene images. "
            f'<a href="/storybook/{slug}/scenes">Open render variants</a></p>'
        )
    sheet_name = escape(sheet.relative_to(folder).as_posix())
    cards = read_contact_sheet(sheet)
    figures = []
    missing = []
    for card in cards:
        src = (
            card.source
            if RASTER_DATA_URL.fullmatch(card.source)
            else local_link(folder, sheet, slug, card.source, image=True)
        )
        if not src:
            missing.append(card.source)
            continue
        if card.whole:
            figures.append(
                f'<figure class="contact-whole"><a href="{escape(src, quote=True)}" '
                f'target="_blank" rel="noopener"><img src="{escape(src, quote=True)}" '
                f'alt="{escape(card.alt or "Contact sheet")}" loading="lazy" decoding="async">'
                f"</a><figcaption>The whole sheet, as one image</figcaption></figure>"
            )
            continue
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
    if figures:
        body = '<div class="edition-gallery">' + "".join(figures) + "</div>"
    elif missing:
        body = (
            "<p>Image unavailable: the sheet points at "
            + ", ".join(f"<code>{escape(item)}</code>" for item in missing[:5])
            + ", which is not an image inside the book.</p>"
        )
    else:
        body = "<p>Cannot parse this sheet: it has no images Studio can read.</p>"
    if not selected:
        parts.append(f"<h2>Contact sheet file</h2><p><code>{sheet_name}</code></p>{body}")
    else:
        parts.append(
            f'<details class="contact-file"><summary>Contact sheet file · <code>{sheet_name}'
            f"</code></summary>{body}</details>"
        )
    return "".join(parts)


def local_link(
    folder: Path,
    source: Path,
    slug: str,
    target: str,
    image: bool,
    routes: dict[Path, str] | None = None,
) -> str | None:
    """A link inside the book, routed through Studio; `routes` maps files (the reading
    HTML of each language) to the Studio view that shows them."""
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

    if routes and not image and path in routes:
        return routes[path]
    media = PROJECT_MEDIA.get(path.suffix.lower())
    if not media or (image and not media.startswith("image/")):
        return None
    fragment = url.fragment
    if fragment and media == "text/markdown":
        fragment = "doc-" + fragment
    tail = "#" + fragment if fragment else ""
    return f"/storybook/{slug}/materials/{quote(relative)}{tail}"


def file_response(path: Path, media_type: str) -> FileResponse:
    """A file as stored. HTML runs sandboxed without scripts; its images load only from
    Studio (the same book's files) or data URLs."""
    return FileResponse(
        path,
        media_type=media_type,
        headers={
            "Cache-Control": "no-cache" if media_type.startswith("image/") else "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": (
                "sandbox allow-popups allow-top-navigation-by-user-activation; "
                "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'"
            ),
        },
    )


def manuscript_context(
    root: Path, slug: str, files: dict[str, Path], path: Path
) -> tuple[Language, list[Language], bool] | None:
    """(language, all languages, is current) when `path` is a version of a manuscript."""
    if path.suffix.lower() not in {".md", ".txt"}:
        return None
    languages = book_languages(root, slug, files)
    folder = (root / slug).resolve()
    for language in languages:
        if language.manuscript is None:
            continue
        if path == language.manuscript:
            return language, languages, True
        found = versions.versions(
            folder, language.manuscript, language.tag, language.primary, languages[0].tag
        )
        if path in {version.path for version in found}:
            return language, languages, False
    return None


def approval_note(folder: Path, language: Language) -> str:
    try:
        manifest = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        states = kit.approvals(folder, manifest)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""
    entry = next(
        (item for item in states if (item.get("language") or "") == (language.tag or "")), None
    )
    if entry is None:
        return ""
    status = entry["status"]
    text = {
        "approved": f"Owner approval: approved on {entry.get('approved_on', '?')}",
        "missing": "Owner approval: missing for this version",
        "stale": "Owner approval: stale — " + str(entry.get("problem") or ""),
        "invalid": "Owner approval: invalid — " + str(entry.get("problem") or ""),
    }.get(status, f"Owner approval: {status}")
    return f'<span class="status status-{escape(status)}">{escape(text)}</span>'


def manuscript_banner(slug: str, folder: Path, language: Language, current: bool, path: Path) -> str:
    relative = escape(path.relative_to(folder).as_posix())
    compare = f"/storybook/{slug}/versions{language.query}"
    if not current:
        joiner = "&" if language.query else "?"
        return (
            '<div class="version-banner" data-kind="historical" role="note">'
            f"<p><strong>Earlier version</strong> · {escape(language_label(language))} · "
            f"<code>{relative}</code> · read-only. The current manuscript is "
            f"<code>{escape(language.manuscript.name)}</code>.</p><p>"
            f'<a href="/storybook/{slug}/files/manuscript{language.query}">Open the current text</a>'
            f' · <a href="{compare}{joiner}from={quote(path.name)}">Compare with the current text</a>'
            f' · <a href="{compare}">All versions</a></p></div>'
        )
    fresh = (
        drift_note(slug, language, versions.freshness(path, language.reading, language.edition))
        if language.reading
        else '<p class="version-unknown">No built edition in this language yet.</p>'
    )
    return (
        '<div class="version-banner" data-kind="current">'
        f"<p><strong>Current manuscript</strong> · {escape(language_label(language))} · "
        f"<code>{relative}</code> · {approval_note(folder, language)}</p>"
        f'<p><a href="{compare}">Versions and changes</a></p>'
        + fresh
        + "</div>"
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
        root = library_root()
        folder = (root / slug).resolve()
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
                "← Cast</a>"
            )
        context = manuscript_context(root, slug, files, path)
        banner = ""
        bar = switch
        text_lang = lang
        editable = key if key in EDITABLE else ""
        language_page = False
        if context:
            language, languages, is_current = context
            banner = manuscript_banner(slug, folder, language, is_current, path)
            if is_current:
                reading = (
                    f'<a href="/storybook/{slug}/view/preview{language.query}" data-keep-scene>'
                    "Read built edition</a>"
                    if language.reading
                    else ""
                )
                bar = f'<div class="view-bar">{switch}{reading}</div>'
            else:
                bar = ""
            text_lang = language.tag
            lang = "" if language.primary else language.tag
            current = "manuscript" if is_current else "versions"
            language_page = is_current
            if not is_current:
                editable = ""
            elif not editable:
                editable = "manuscript"
        tag = f' lang="{escape(text_lang)}"' if text_lang else ""
        return book_page(
            slug,
            title,
            files,
            current,
            document_title or label,
            back
            + bar
            + banner
            + f'<article class="project-document"{tag} data-revision="{snapshot["revision"]}">'
            + f"{html}</article>",
            artifact=path.relative_to(folder).as_posix(),
            editable=editable,
            lang=lang,
            language_page=language_page,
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
    root = library_root()
    path = writable_text(slug, key, root, lang)
    lines, end = paragraph_snapshot(path, line, revision)
    folder = (root / slug).resolve()
    return {
        "text": "".join(lines[line:end]).rstrip("\r\n"),
        "path": path.relative_to(folder).as_posix(),
        "next_version": next_version(path).relative_to(folder).as_posix(),
        "approval": text_approval(folder, key, lang),
        "renew": renewals(folder, key, lang),
    }


def renewals(folder: Path, key: str, lang: str | None) -> list[str]:
    """What a saved edit of this text makes out of date, for the note beside the editor."""
    try:
        manifest = json.loads((folder / "project.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    artifacts = manifest.get("artifacts") if isinstance(manifest.get("artifacts"), dict) else {}
    translations = [t for t in manifest.get("translations") or [] if isinstance(t, dict)]
    found = []
    if key == "brief":
        found.append("the brief's confirmation with the owner (Status: confirmed and the date)")
        found.append("the manuscript's self-check, which records the brief it used (story_check.py report --write)")
    elif key == "manuscript":
        found.append("the self-check of the new version (story_check.py report --write)")
        found.append("the owner's approval of the new words (approval.py record)")
        if not lang and translations:
            languages = ", ".join(str(t.get("language")) for t in translations)
            found.append(f"the translation checks and approvals ({languages}): their primary text changed")
        if not lang and "characters" in artifacts:
            found.append("the character and world register anchors (story-write, after approval)")
        if "edition" in artifacts or "preview" in artifacts:
            found.append("the built edition (build_edition.py --release) once approved")
    return found


def text_approval(folder: Path, key: str, lang: str | None) -> str | None:
    """The owner-approval status of the manuscript being edited, if it is one."""
    if key != "manuscript":
        return None
    try:
        manifest = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        states = kit.approvals(folder, manifest)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if not lang:
        return states[0]["status"] if states else None
    return next((entry["status"] for entry in states if entry.get("language") == lang), None)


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
    return {"url": text_url(slug, key, lang), "renew": renewals(folder, key, lang)}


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
    # The catalog title is project.json's; a built edition takes its title from the
    # manuscript's first "# " heading, which this does not change.
    return {"title": new_title, "reader_title_from": "the manuscript's first # heading"}
