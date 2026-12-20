"""Manuscript versions per language and a scene-by-scene comparison of two of them,
or of a version and the built edition."""

from html import escape
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Query

from . import kit, versions
from .library import (
    book_languages,
    book_page,
    edition_source,
    file_date,
    language_label,
    language_switch,
    library_root,
    pick_language,
    read_manifest,
    read_project,
)

router = APIRouter(prefix="/storybook/{slug}")
EDITION = "edition"


def scene_table(old_label: str, new_label: str, old: dict | None, new: dict | None) -> str:
    """Side-by-side paragraphs of one scene with changed words marked."""
    rows = []
    heading_old = (old or {}).get("heading", "")
    heading_new = (new or {}).get("heading", "")
    if heading_old != heading_new:
        left, right = versions.word_diff(heading_old, heading_new)
        rows.append(f'<tr class="diff-heading"><td>{left}</td><td>{right}</td></tr>')
    pairs = versions.paragraph_pairs((old or {}).get("paragraphs", []), (new or {}).get("paragraphs", []))
    for before, after in pairs:
        if before == after:
            rows.append(
                f'<tr class="diff-same"><td>{escape(before)}</td><td>{escape(after)}</td></tr>'
            )
            continue
        left, right = versions.word_diff(before or "", after or "")
        rows.append(
            f'<tr class="diff-changed"><td data-side="{escape(old_label)}">{left or "—"}</td>'
            f'<td data-side="{escape(new_label)}">{right or "—"}</td></tr>'
        )
    return (
        '<div class="table-scroll"><table class="diff-table"><thead><tr>'
        f'<th scope="col">{escape(old_label)}</th><th scope="col">{escape(new_label)}</th>'
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )


@router.get("/versions")
def versions_page(
    slug: str,
    lang: str | None = None,
    from_: str | None = Query(default=None, alias="from"),
    to: str | None = None,
):
    return render_versions(slug, lang, from_, to)


def render_versions(slug: str, lang: str | None, old: str | None, new: str | None):
    root = library_root()
    title, files = read_project(root, slug)
    folder = (root / slug).resolve()
    languages = book_languages(root, slug, files)
    language = pick_language(languages, lang)
    if language.manuscript is None:
        raise HTTPException(404, f"No manuscript in {language.tag}")
    found = versions.versions(
        folder, language.manuscript, language.tag, language.primary, languages[0].tag
    )
    by_name = {version.name: version for version in found}
    current = language.manuscript.name
    try:
        approvals = {
            (item.get("language") or ""): item
            for item in kit.approvals(folder, read_manifest(root, slug))
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        approvals = {}
    approval = approvals.get(language.tag or "", {})
    approved = (approval.get("approved") or "").rsplit("/", 1)[-1]
    source = edition_source(folder, language) if language.reading else None
    built = source.rsplit("/", 1)[-1] if source else None
    base = f"/storybook/{slug}/versions"
    query = language.query
    joiner = "&" if query else "?"

    rows = []
    for version in reversed(found):
        marks = []
        if version.name == current:
            marks.append('<span class="status status-current">current</span>')
        if version.name == approved:
            state = approval.get("status", "")
            marks.append(
                f'<span class="status status-{"approved" if state == "approved" else "stale"}">'
                f"approved {escape(approval.get('approved_on', ''))}</span>"
            )
        if version.name == built:
            marks.append('<span class="status status-built">built edition</span>')
        relative = version.path.relative_to(folder).as_posix()
        compare = (
            f'<a href="{base}{query}{joiner}from={quote(version.name)}">Compare with current</a>'
            if version.name != current
            else ""
        )
        rows.append(
            f'<tr><th scope="row"><a href="/storybook/{slug}/materials/{quote(relative)}">'
            f"{escape(version.name)}</a></th><td>{file_date(version.path)}</td>"
            f"<td>{' '.join(marks)}</td><td>{compare}</td></tr>"
        )
    table = (
        '<div class="table-scroll"><table class="review-table"><thead><tr><th scope="col">'
        'Version</th><th scope="col">File date</th><th scope="col">Markers</th>'
        f'<th scope="col"></th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    )

    choices = [version.name for version in found] + ([EDITION] if language.reading else [])
    names = {EDITION: "Built edition"}
    previous = next((v.name for v in reversed(found) if v.name != current), None)
    old = old if old in choices else (EDITION if language.reading else previous)
    new = new if new in choices else current

    def options(selected: str | None) -> str:
        return "".join(
            f'<option value="{escape(name)}"{" selected" if name == selected else ""}>'
            f"{escape(names.get(name, name + (' (current)' if name == current else '')))}</option>"
            for name in choices
        )

    hidden = (
        f'<input type="hidden" name="lang" value="{escape(language.tag)}">'
        if not language.primary
        else ""
    )
    form = (
        f'<form class="compare-form" method="get" action="{base}">{hidden}'
        f'<label>From <select name="from">{options(old)}</select></label>'
        f'<label>To <select name="to">{options(new)}</select></label>'
        '<button type="submit">Compare</button></form>'
    )

    def side(name: str | None) -> tuple[str, dict | None]:
        if name == EDITION:
            return "Built edition", versions.edition_scenes(language.reading, language.edition)
        version = by_name.get(name or "")
        if version is None:
            return name or "—", None
        return name, versions.manuscript_scenes(version.path)

    diff = ""
    if old and new and old != new:
        old_label, old_scenes = side(old)
        new_label, new_scenes = side(new)
        if old_scenes is None or new_scenes is None:
            diff = "<p>One of the two texts has no scenes Studio can read.</p>"
        else:
            changed = versions.differing(old_scenes, new_scenes)
            same = [scene for scene in new_scenes if scene not in changed]
            parts = [
                f'<p class="diff-summary"><strong>{len(changed)} of '
                f"{len(set(old_scenes) | set(new_scenes))} scenes differ</strong> between "
                f"<code>{escape(old_label)}</code> and <code>{escape(new_label)}</code>.</p>"
            ]
            for scene in changed:
                note = (
                    " · only in " + escape(new_label)
                    if scene not in old_scenes
                    else (" · only in " + escape(old_label) if scene not in new_scenes else "")
                )
                parts.append(
                    f'<section class="diff-scene" id="scene-{scene}"><h3>{scene}{note}</h3>'
                    + scene_table(old_label, new_label, old_scenes.get(scene), new_scenes.get(scene))
                    + "</section>"
                )
            if same:
                parts.append(f'<p class="diff-unchanged">Unchanged: {", ".join(same)}</p>')
            diff = "".join(parts)
    switch = language_switch(languages, language, base, lambda item: item.manuscript is not None)
    content = (
        f"<h1>Versions and changes</h1>{switch}"
        f"<p>{escape(language_label(language))} · current manuscript <code>"
        f"{escape(language.manuscript.relative_to(folder).as_posix())}</code></p>"
        "<p>Editing a paragraph in Studio saves the next version and points the book at it; "
        "earlier versions stay. When the words change, the owner's approval of the earlier "
        "words no longer covers the current text.</p>"
        f"<h2>Versions</h2>{table}"
        f'<h2 id="compare">Compare</h2>{form}'
        '<p class="diff-note">Compared as read aloud: link syntax, emphasis and line '
        "wrapping are ignored.</p>"
        + diff
    )
    return book_page(
        slug,
        title,
        files,
        "versions",
        f"Versions · {title}",
        content,
        lang="" if language.primary else language.tag,
        language_page=True,
        workspace=False,
    )
