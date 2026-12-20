"""The book overview: stage, brief, approvals per language, cast sheets, the built
edition's freshness and the audit, each linked to its evidence.

Everything comes from the Kit's own checks (`story_check.py status`, `approval.py`,
`audit_project.py`); Studio never records an approval itself.
"""

from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter

from . import kit, versions
from .artbook import load_board, read_review, review_path
from .characters import cast_cards
from .library import (
    Language,
    book_languages,
    book_page,
    edition_source,
    has_cast,
    has_reading,
    has_scenes,
    language_label,
    library_root,
    next_step,
    pick_language,
    read_manifest,
    read_project,
    section_url,
)

router = APIRouter(prefix="/storybook/{slug}")


def chip(status: str, text: str | None = None) -> str:
    return f'<span class="status status-{escape(status)}">{escape(text or status)}</span>'


def language_review(folder: Path, language: Language, approval: dict | None) -> dict:
    fresh = (
        versions.freshness(language.manuscript, language.reading, language.edition)
        if language.reading
        else {"status": "none", "scenes": []}
    )
    manuscript = language.manuscript.relative_to(folder).as_posix() if language.manuscript else None
    return {
        "language": language.tag,
        "primary": language.primary,
        "check": kit.check_report(folder, manuscript) if manuscript else None,
        "manuscript": language.manuscript.relative_to(folder).as_posix()
        if language.manuscript
        else None,
        "approval": approval,
        "edition": language.reading.relative_to(folder).as_posix() if language.reading else None,
        "edition_source": edition_source(folder, language) if language.reading else None,
        "freshness": fresh,
    }


def review_data(slug: str) -> dict:
    """Everything the overview shows, as data (also served at /api/review)."""
    root = library_root()
    title, files = read_project(root, slug)
    folder = (root / slug).resolve()
    manifest = read_manifest(root, slug)
    status = kit.book_status(folder)
    try:
        approvals = {
            (item.get("language") or ""): item for item in kit.approvals(folder, manifest)
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        approvals = {}
        status = status or {"error": str(error)}
    languages = [
        language_review(folder, language, approvals.get(language.tag or ""))
        for language in book_languages(root, slug, files)
    ]
    listed = {entry["language"] for entry in languages}
    # Languages the brief asks for that have no translation yet (approval.py reports them).
    requested = [
        {"language": tag, "approval": item}
        for tag, item in approvals.items()
        if tag not in listed and item.get("manuscript") is None
    ]
    cast = {"status": "none", "sheets": [], "expressions": [], "lineup": []}
    style = None
    if "artbook_board" in files:
        try:
            _, _, board, _ = load_board(slug)
            cards = cast_cards(board)
            cast = {
                "board": board.version,
                **{role: [item.id for item in items] for role, items in cards.items()},
            }
            review = read_review(review_path(folder, board.version), board)
            style = review.selected_style
        except (LookupError, OSError, ValueError) as error:
            cast = {"status": "invalid", "problem": str(error)}
        try:
            cast.update(approval=kit.cast_approval(folder, manifest))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    stage = next((s for s in (status or {}).get("stages", []) if s["stage"] == "brief"), None)
    return {
        "book": slug,
        "title": title,
        "stage": status,
        "next": next_step(status),
        "brief": stage,
        "languages": languages,
        "requested": requested,
        "cast": cast,
        "selected_style": style,
    }


@router.get("/api/review")
def api_review(slug: str):
    return review_data(slug)


@router.get("/api/audit")
def api_audit(slug: str):
    """The ordinary audit and the publishing check (`--require-approval`), run now."""
    root = library_root()
    read_project(root, slug)
    folder = (root / slug).resolve()
    with ThreadPoolExecutor(max_workers=2) as pool:
        ordinary = pool.submit(kit.run_audit, folder, False)
        publishing = pool.submit(kit.run_audit, folder, True)
        return {"audit": ordinary.result(), "publishing": publishing.result()}


APPROVAL_TEXT = {
    "approved": "Approved",
    "missing": "Current text approval missing",
    "stale": "Approval is stale",
    "invalid": "Approval record is invalid",
}


def approval_row(slug: str, entry: dict, labels: dict[str, str]) -> str:
    approval = entry["approval"] or {"status": "unknown", "problem": "approval.py did not run"}
    status = approval["status"]
    tag = entry["language"]
    query = "" if entry["primary"] else f"?lang={quote(tag)}"
    detail = f"<code>{escape(entry['manuscript'] or 'no manuscript')}</code>"
    if approval.get("approved_on"):
        detail += f" · approved {escape(approval['approved_on'])}"
        if approval.get("approved") and approval["approved"] != entry["manuscript"]:
            detail += f" (for <code>{escape(approval['approved'])}</code>)"
    if approval.get("problem") and status != "missing":
        detail += f"<br>{escape(str(approval['problem']))}"
    check = entry.get("check")
    if check:
        verdict = {True: "passed", False: "not passing", None: "unknown"}[check["ok"]]
        detail += f"<br>Self-check {verdict}: {escape(str(check['detail']))}"
    action = (
        "Show the owner the full text; the agent records the answer with "
        f"<code>approval.py record{' --language ' + escape(tag) if not entry['primary'] else ''}"
        "</code> (story-approve)"
        if status != "approved"
        else "No action"
    )
    return (
        f"<tr><th scope=\"row\">Text approval · {escape(labels[tag])}</th>"
        f"<td>{chip(status, APPROVAL_TEXT.get(status, status))}</td><td>{detail}</td>"
        f'<td><a href="/storybook/{slug}/files/manuscript{query}">Review current text</a>'
        f"<br><small>{action}</small></td></tr>"
    )


def edition_row(slug: str, entry: dict, labels: dict[str, str]) -> str:
    tag = entry["language"]
    query = "" if entry["primary"] else f"?lang={quote(tag)}"
    fresh = entry["freshness"]
    if entry["edition"] is None:
        return (
            f'<tr><th scope="row">Built edition · {escape(labels[tag])}</th>'
            f"<td>{chip('missing', 'Not built')}</td><td>No edition in this language yet.</td>"
            "<td><small>build_edition.py (story-review)</small></td></tr>"
        )
    source = (
        f" · built from <code>{escape(entry['edition_source'])}</code>"
        if entry["edition_source"]
        else " · source unknown"
    )
    detail = f"<code>{escape(entry['edition'])}</code>{source}"
    if fresh["status"] == "differs":
        count = len(fresh["scenes"])
        state = chip("stale", f"{count} scene{'s' if count != 1 else ''} differ")
        joiner = "&" if query else "?"
        detail += (
            "<br>Differs from the current manuscript in "
            + ", ".join(
                f'<a href="/storybook/{slug}/versions{query}{joiner}from=edition#scene-{scene}">'
                f"{scene}</a>"
                for scene in fresh["scenes"][:10]
            )
            + (" …" if count > 10 else "")
        )
    elif fresh["status"] == "same":
        state = chip("approved", "Same words as the current text")
    else:
        state = chip("unknown", "Source unknown")
        detail += f"<br>{escape(fresh.get('reason', ''))}"
    return (
        f'<tr><th scope="row">Built edition · {escape(labels[tag])}</th><td>{state}</td>'
        f'<td>{detail}</td><td><a href="/storybook/{slug}/view/preview{query}">'
        "Read built edition</a></td></tr>"
    )


def cast_rows(slug: str, data: dict) -> str:
    cast = data["cast"]
    if cast.get("status") == "none":
        return (
            f'<tr><th scope="row">Cast</th><td>{chip("missing", "No art book yet")}</td>'
            "<td>Turnaround sheets, expression sheets and the height line-up come with the art "
            "book.</td><td><small>story-artbook</small></td></tr>"
        )
    if cast.get("status") == "invalid":
        return (
            f'<tr><th scope="row">Cast</th><td>{chip("invalid")}</td>'
            f"<td>{escape(cast.get('problem', ''))}</td><td></td></tr>"
        )
    approval = cast.get("approval") or {"status": "unknown"}
    status = approval["status"]
    detail = f"Board <code>{escape(cast['board'])}</code>"
    if approval.get("approved_on"):
        detail += f" · approved {escape(approval['approved_on'])} on {escape(str(approval.get('board')))}"
    if approval.get("problem"):
        detail += f"<br>{escape(str(approval['problem']))}"
    sheets = len(cast["sheets"])
    expressions = len(cast["expressions"])
    lineup = cast["lineup"]
    evidence = (
        f"{sheets} turnaround sheet{'s' if sheets != 1 else ''} · "
        f"{expressions} expression sheet{'s' if expressions != 1 else ''} · "
        + ("height line-up " + ", ".join(f"<code>{escape(i)}</code>" for i in lineup) if lineup else "no height line-up")
    )
    if not sheets or not lineup:
        sheet_state = chip("missing", "Incomplete")
    elif not expressions:
        sheet_state = chip("missing", "No expression sheets")
    else:
        sheet_state = chip("approved", "Complete")
    style = data["selected_style"]
    return (
        f'<tr><th scope="row">Cast approval</th>'
        f"<td>{chip(status, APPROVAL_TEXT.get(status, status).replace('Current text approval', 'Cast approval'))}</td>"
        f'<td>{detail}</td><td><a href="/storybook/{slug}/characters">Open the cast</a>'
        "<br><small>The owner approves the sheets; the agent records it with "
        "<code>approval.py record --cast</code></small></td></tr>"
        f'<tr><th scope="row">Character and expression sheets</th><td>{sheet_state}</td>'
        f"<td>{evidence}</td>"
        f'<td><a href="/storybook/{slug}/characters#cast-lineup">Height line-up</a></td></tr>'
        f'<tr><th scope="row">Illustration style</th>'
        f"<td>{chip('approved', 'Chosen') if style else chip('missing', 'Open')}</td>"
        f"<td>{('<code>' + escape(style) + '</code> on board ' + escape(cast['board'])) if style else 'No style selected yet'}</td>"
        f'<td><a href="/storybook/{slug}/artbook#artbook-style">Style options</a></td></tr>'
    )


def stages_list(status: dict | None) -> str:
    if not status or "stages" not in status:
        return "<p>Studio cannot read this book's stage (<code>story_check.py status</code> failed).</p>"
    rows = "".join(
        f"<li>{chip(stage['status'] if stage['status'] != 'done' else 'approved', stage['status'])} "
        f"<strong>{escape(stage['stage'])}</strong> — {escape(str(stage['detail']))} "
        f"<small>({escape(stage['skill'])})</small></li>"
        for stage in status["stages"]
    )
    legacy = (
        "<p>This book predates the story pipeline; see the legacy-book route in story-workflow.</p>"
        if status.get("legacy")
        else ""
    )
    return f'<ol class="stage-list">{rows}</ol>{legacy}'


@router.get("")
def book(slug: str, lang: str | None = None):
    root = library_root()
    title, files = read_project(root, slug)
    folder = (root / slug).resolve()
    languages = book_languages(root, slug, files)
    language = pick_language(languages, lang)
    data = review_data(slug)
    location = f"/storybook/{slug}"
    ready = has_reading(files)
    cover = (
        f'<img class="book-cover" src="{location}/files/cover" alt="">' if "cover" in files else ""
    )
    actions = []
    if "manuscript" in files:
        actions.append(
            f'<a class="studio-action primary" href="{location}/files/manuscript{language.query}">'
            "Review current text</a>"
        )
    if ready:
        actions.append(
            f'<a class="studio-action" href="{section_url(slug, "preview", files)}{language.query}">'
            "Read built edition</a>"
        )
    if "artbook" in files or "artbook_board" in files:
        actions.append(
            f'<a class="studio-action" href="{section_url(slug, "artbook", files)}">Open the art book</a>'
        )
    if has_cast(files):
        actions.append(f'<a class="studio-action" href="{location}/characters">Cast</a>')
    if has_scenes(folder, files):
        actions.append(f'<a class="studio-action" href="{location}/scenes">Render variants</a>')
    labels = {item.tag: language_label(item) for item in languages}
    language_links = "".join(
        f"<li><strong>{escape(language_label(item))}</strong>"
        + (" · primary" if item.primary else "")
        + (
            f' · <a href="{location}/files/manuscript{item.query}">current text</a>'
            if item.manuscript
            else " · no manuscript yet"
        )
        + (
            f' · <a href="{location}/view/preview{item.query}">built edition</a>'
            if item.reading
            else " · no built edition in this language yet"
        )
        + "</li>"
        for item in languages
    )
    status_line = (
        f'<p class="book-stage">Next step: <strong>{escape(data["next"])}</strong></p>'
        if files
        else "<p>No book materials yet.</p>"
    )
    if data["stage"] and data["stage"].get("next"):
        status_line += f'<p class="book-next"><small>{escape(data["stage"]["next"])}</small></p>'
    brief = data["brief"]
    brief_row = ""
    if brief:
        brief_status = "approved" if brief["status"] == "done" else brief["status"]
        brief_text = "Confirmed" if brief["status"] == "done" else (
            "No structured brief" if brief["status"] == "missing" else "Open questions"
        )
        brief_link = (
            f'<a href="{location}/files/brief">Read the brief</a>' if "brief" in files else ""
        )
        brief_row = (
            f'<tr><th scope="row">Brief</th><td>{chip(brief_status, brief_text)}</td>'
            f"<td>{escape(str(brief['detail']))}</td><td>{brief_link}<br>"
            "<small>story-brief</small></td></tr>"
        )
    rows = (
        brief_row
        + "".join(approval_row(slug, entry, labels) for entry in data["languages"])
        + "".join(
            f'<tr><th scope="row">Text approval · {escape(entry["language"])}</th>'
            f"<td>{chip('missing', 'No translation yet')}</td>"
            f"<td>{escape(str(entry['approval'].get('problem') or ''))}</td>"
            "<td><small>story-translate</small></td></tr>"
            for entry in data["requested"]
        )
        + "".join(edition_row(slug, entry, labels) for entry in data["languages"])
        + cast_rows(slug, data)
    )
    decisions = (
        '<section class="book-review" aria-labelledby="decisions">'
        '<h2 id="decisions">Decisions and evidence</h2>'
        '<div class="table-scroll" tabindex="0" role="region" aria-label="Decisions">'
        '<table class="review-table"><thead><tr><th scope="col">What</th><th scope="col">Status'
        '</th><th scope="col">Evidence</th><th scope="col">Where</th></tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
        '<section id="audit" class="audit-results" aria-live="polite" '
        f'data-url="{location}/api/audit"><h3>Audit</h3>'
        '<p class="audit-loading">Running the project audit and the publishing check…</p>'
        "<noscript><p>Run <code>audit_project.py --quiet</code> and "
        "<code>--require-approval</code> to see the audit.</p></noscript></section>"
        '<details class="stages"><summary>All stages</summary>'
        f"{stages_list(data['stage'])}</details></section>"
    )
    content = (
        f'<section class="book-overview"><div><h1>{escape(title)}</h1>{status_line}'
        + ('<div class="book-actions">' + "".join(actions) + "</div>" if actions else "")
        + (f'<ul class="book-languages">{language_links}</ul>' if languages else "")
        + f"</div>{cover}</section>"
        + (decisions if files else "")
        + '<script src="/static/overview.js" defer></script>'
    )
    return book_page(
        slug,
        title,
        files,
        "overview",
        title,
        content,
        lang="" if language.primary else language.tag,
        language_page=True,
    )
