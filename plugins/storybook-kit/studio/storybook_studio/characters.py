"""The cast: character turnaround sheets, expression sheets and the height line-up.

These are the art-book board cards the owner approves together with
`approval.py record --cast` (story-artbook): every `character` card (a turnaround
sheet, or `<character>-expressions` for an expression sheet) and the line-up card
(`lineup`; legacy boards used `family-height` or `scale`), next to the character
register's states.
"""

import hashlib
import json
from html import escape
from pathlib import Path

from fastapi import APIRouter

from . import kit
from .artbook import IMAGE_TYPES, Board, Item, load_board
from .character_register import Character, read_register, state_card_path
from .library import book_page, library_root, project_file, read_manifest, read_project
from .previews import preview_img

router = APIRouter()
EXPRESSIONS = "-expressions"
LEGACY_LINEUP = ("family-height", "scale", "height", "relative-sizes")


def lineup_ids() -> tuple[str, ...]:
    try:
        current = tuple(kit.approval().LINEUP)
    except (ImportError, AttributeError):
        current = ("lineup", "cast-lineup", "height-lineup")
    return current + LEGACY_LINEUP


def cast_cards(board: Board | None) -> dict[str, list[Item]]:
    """Board cards by role: turnaround sheets, expression sheets and the line-up."""
    found = {"sheets": [], "expressions": [], "lineup": []}
    if board is None:
        return found
    lineup = lineup_ids()
    for item in board.items:
        if item.id in lineup:
            found["lineup"].append(item)
        elif item.kind == "character" and item.id.endswith(EXPRESSIONS):
            found["expressions"].append(item)
        elif item.kind == "character":
            found["sheets"].append(item)
    return found


def image_exists(folder: Path, relative: str) -> bool:
    try:
        return project_file(folder, relative).suffix.lower() in IMAGE_TYPES
    except (OSError, ValueError, RuntimeError):
        return False


def digest(folder: Path, relative: str) -> str | None:
    try:
        return hashlib.sha256(project_file(folder, relative).read_bytes()).hexdigest()
    except (OSError, ValueError, RuntimeError):
        return None


def card_decision(folder: Path, item: Item, approval: dict | None) -> str:
    """Where this card stands against the recorded cast approval."""
    items = approval.get("items") if isinstance(approval, dict) else None
    if not isinstance(items, dict):
        return '<span class="status status-missing">No cast approval yet</span>'
    if item.id not in items:
        return '<span class="status status-missing">Not in the cast approval</span>'
    if digest(folder, item.image) != items[item.id]:
        return '<span class="status status-stale">Changed since the cast approval</span>'
    return (
        '<span class="status status-approved">Approved on '
        f"{escape(str(approval.get('approved_on', '?')))}</span>"
    )


def earlier_notes(folder: Path, board: Board, item_id: str) -> list[tuple[str, str]]:
    """(board version, text) of review comments on this card in other board versions."""
    directory = folder / "artbook" / "reviews"
    if directory.is_symlink() or not directory.is_dir():
        return []
    notes = []
    for path in sorted(directory.glob("*.json")):
        if path.is_symlink() or path.stem == board.version:
            continue
        try:
            review = json.loads(path.read_text(encoding="utf-8"))
            comments = review.get("comments", []) if isinstance(review, dict) else []
        except (OSError, ValueError):
            continue
        for comment in comments:
            if isinstance(comment, dict) and comment.get("item_id") == item_id:
                notes.append((path.stem, str(comment.get("text", ""))))
    return notes


def sheet_figure(slug: str, folder: Path, board: Board, item: Item, role: str, approval) -> str:
    location = f"/storybook/{slug}"
    image = f"{location}/artbook/images/{item.id}?v={board.version}"
    caption = escape(item.caption) if item.caption else ""
    revision = getattr(item, "revision", None)
    notes = earlier_notes(folder, board, item.id)
    history = ""
    if notes:
        history = (
            '<details class="cast-history"><summary>Earlier review notes '
            f"({len(notes)})</summary><ul>"
            + "".join(
                f"<li><strong>{escape(version)}</strong> {escape(text)}</li>"
                for version, text in notes
            )
            + "</ul></details>"
        )
    picture = (
        f'<a class="cast-image" href="{image}" target="_blank" rel="noopener">'
        + preview_img(slug, item.image, item.title, 1280, "(max-width: 760px) 100vw, 640px")
        + "</a>"
        if image_exists(folder, item.image)
        else '<div class="variant-empty">Image missing</div>'
    )
    return (
        f'<figure class="cast-sheet" id="cast-{item.id}">{picture}<figcaption>'
        f"<strong>{escape(role)}</strong> · {escape(item.title)}"
        + (f" · {escape(str(revision))}" if revision else "")
        + f"<br>{card_decision(folder, item, approval)}"
        + (f"<br>{caption}" if caption else "")
        + f'<br><a href="{location}/artbook#{item.id}">Card {escape(item.id)} in the art book '
        f"({escape(board.version)})</a>{history}</figcaption></figure>"
    )


def render_character(
    slug: str,
    folder: Path,
    character: Character,
    board: Board | None,
    approval,
    used: set[str],
) -> str:
    location = f"/storybook/{slug}"
    name = escape(character.name)
    items = {item.id: item for item in board.items if item.kind == "character"} if board else {}
    references = [state.reference_item for state in character.states if state.reference_item]
    sheets = []
    for key in dict.fromkeys([character.id, *references]):
        if key in items and key not in used:
            used.add(key)
            sheets.append(sheet_figure(slug, folder, board, items[key], "Turnaround sheet", approval))
        expressions = f"{key}{EXPRESSIONS}"
        if expressions in items and expressions not in used:
            used.add(expressions)
            sheets.append(
                sheet_figure(slug, folder, board, items[expressions], "Expression sheet", approval)
            )
    states = []
    for state in character.states:
        label = escape(state.description or f"{character.name} · {state.id}")
        card = state_card_path(folder, character, state)
        item = items.get(state.reference_item)
        image = ""
        if board and item and image_exists(folder, item.image):
            image = preview_img(slug, item.image, "", 320, "120px")
        target = (
            f"{location}/materials/{card}"
            if card
            else (f"{location}/artbook#{item.id}" if item else None)
        )
        body = f"{image}<span>{label}</span>"
        entry = (
            f'<a class="cast-state" href="{target}">{body}</a>'
            if target
            else f'<span class="cast-state">{body}</span>'
        )
        extra = ""
        if card and item:
            extra = (
                f'<a class="cast-state-board" href="{location}/artbook#{item.id}" '
                f'aria-label="{escape("Art book card: " + (state.description or f"{character.name} · {state.id}"))}">'
                "Art book card</a>"
            )
        elif not item:
            extra = '<span class="character-pending">Reference pending</span>'
        states.append(f"<li>{entry}{extra}</li>")
    description = f"<p>{escape(character.description)}</p>" if character.description else ""
    return (
        f'<section class="character-entry" id="{character.id}"><h3>{name}</h3>{description}'
        + (f'<div class="cast-sheets">{"".join(sheets)}</div>' if sheets else "")
        + (
            f'<ul class="character-states" aria-label="States of {name}">{"".join(states)}</ul>'
            if states
            else ""
        )
        + "</section>"
    )


def cast_status_line(state: dict | None) -> str:
    if state is None:
        return ""
    status = state["status"]
    text = {
        "approved": f"approved on {state.get('approved_on', '?')} (board {state.get('board', '?')})",
        "missing": "not recorded yet — the owner approves the sheets and line-up, then "
        "the agent runs approval.py record --cast (story-artbook)",
        "stale": str(state.get("problem") or "changed since the approval"),
        "invalid": str(state.get("problem") or "invalid"),
        "unconfirmed": str(state.get("problem") or "the neutral turnaround faces are not confirmed"),
    }.get(status, status)
    return (
        '<p class="cast-approval">Cast approval: '
        f'<span class="status status-{escape(status)}">{escape(status)}</span> '
        f"{escape(text)}</p>"
    )


@router.get("/storybook/{slug}/characters")
def characters(slug: str):
    root = library_root()
    title, files = read_project(root, slug)
    folder = (root / slug).resolve()
    if "characters" not in files and "artbook_board" not in files:
        raise LookupError("This book has no cast yet")
    register = (
        read_register(files["characters"])
        if "characters" in files
        else None
    )
    try:
        _, _, board, _ = load_board(slug)
    except (LookupError, OSError, ValueError):
        board = None
    manifest = read_manifest(root, slug)
    approval = manifest.get("cast_approval")
    state = None
    if board is not None:
        try:
            state = kit.cast_approval(folder, manifest)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            state = None
    cards = cast_cards(board)
    used: set[str] = set()
    sections = []
    if cards["lineup"]:
        figures = "".join(
            sheet_figure(slug, folder, board, item, "Height line-up", approval)
            for item in cards["lineup"]
        )
        sections.append(
            '<section id="height-lineup" class="cast-lineup"><h2>Height line-up</h2>'
            f"{figures}</section>"
        )
    elif board is not None:
        sections.append(
            '<section id="height-lineup"><h2>Height line-up</h2><p>No line-up card yet: the art '
            "book adds a scene card with the id <code>lineup</code>.</p></section>"
        )
    entries = (
        "".join(
            render_character(slug, folder, character, board, approval, used)
            for character in register.characters
        )
        if register
        else ""
    )
    if entries:
        sections.append(
            f'<section id="cast-characters"><h2>Characters</h2>'
            f'<div class="character-grid">{entries}</div></section>'
        )
    others = [
        item for item in cards["sheets"] + cards["expressions"] if item.id not in used
    ]
    if others:
        sections.append(
            '<section id="cast-other"><h2>Other character sheets</h2><div class="cast-sheets">'
            + "".join(
                sheet_figure(
                    slug,
                    folder,
                    board,
                    item,
                    "Expression sheet" if item.id.endswith(EXPRESSIONS) else "Turnaround sheet",
                    approval,
                )
                for item in others
            )
            + "</div></section>"
        )
    intro = (
        "<p>Turnaround sheets, expression sheets and the height line-up"
        + (f" of art-book board <code>{escape(board.version)}</code>" if board else "")
        + ". The owner approves them together before scene renders.</p>"
    )
    return book_page(
        slug,
        title,
        files,
        "characters",
        f"Cast · {title}",
        "<h1>Cast</h1>"
        + cast_status_line(state)
        + intro
        + ("".join(sections) if sections else "<p>No characters yet.</p>"),
        workspace=False,
    )
