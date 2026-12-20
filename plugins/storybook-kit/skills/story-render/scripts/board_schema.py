"""One schema for the art-book board and the character register.

The audit, the prompt composer, the study planner and Storybook Studio all validate
these files with the functions below, so a board or register that one of them
accepts is accepted by all of them. Each function returns a list of problems (empty
when the file is valid); none of them raises for bad data.

Board (`artbook/board-<version>.json`):
  - `schema_version` 1, `version` and every card `id` are keys: lowercase letters,
    digits and hyphens, at most 80 characters; card IDs are unique.
  - `kind` is one of style, character, scene, place, prop. `place` and `prop` cards
    are the references of recurring places and props of the world register.
  - every card has a non-empty `title` and a relative `image` path; `caption` is text.
  - a style card has a `revision` key; `style` on any card and `selected_style` name
    a style card of the same board; `prompt` and `render_id` are optional.

Character register (`characters/index.json`):
  - `schema_version` 1 and a `characters` list; character IDs are unique keys.
  - each character has a non-empty `name` and at least one state; state IDs are
    unique keys within the character. `description` and `prompt` are optional text
    (a state without a description shows the character's).
  - a state's `reference_item` is a key and, when a board is given, a card on it.
  - `scenes` maps scene IDs to `visible` / `mentioned` entries that name a declared
    character and state.
"""

import re

KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
KEY_LENGTH = 80
CARD_KINDS = ("style", "character", "scene", "place", "prop")
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")


def is_key(value):
    return isinstance(value, str) and len(value) <= KEY_LENGTH and KEY.fullmatch(value) is not None


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def relative_path(value):
    return (
        isinstance(value, str)
        and bool(value.strip())
        and "\\" not in value
        and not value.startswith("/")
        and ".." not in value.split("/")
    )


def board_problems(board):
    if not isinstance(board, dict):
        return ["the board must be a JSON object"]
    problems = []
    if board.get("schema_version") != 1:
        problems.append("schema_version must be 1")
    if not is_key(board.get("version")):
        problems.append(f"version {board.get('version')!r} must be a key such as 'v01'")
    items = board.get("items")
    if not isinstance(items, list):
        return problems + ["items must be a list of cards"]
    seen, styles = set(), set()
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict):
            problems.append(f"card {index}: must be an object")
            continue
        key = item.get("id")
        label = f"card {key}" if isinstance(key, str) else f"card {index}"
        if not is_key(key):
            problems.append(f"{label}: id must be lowercase letters, digits and hyphens (at most "
                            f"{KEY_LENGTH} characters)")
        elif key in seen:
            problems.append(f"{label}: the id is used twice")
        seen.add(key)
        kind = item.get("kind")
        if kind not in CARD_KINDS:
            problems.append(f"{label}: kind {kind!r} must be one of {', '.join(CARD_KINDS)}")
        if not is_text(item.get("title")):
            problems.append(f"{label}: title is missing")
        if not relative_path(item.get("image")):
            problems.append(f"{label}: image must be a relative path inside the book")
        elif not item["image"].lower().endswith(IMAGE_SUFFIXES):
            problems.append(f"{label}: image must be a .jpg, .png or .webp file")
        if "caption" in item and not isinstance(item["caption"], str):
            problems.append(f"{label}: caption must be text")
        for field in ("prompt",):
            if field in item and not relative_path(item[field]):
                problems.append(f"{label}: {field} must be a relative path inside the book")
        for field in ("render_id",):
            if field in item and not is_key(item[field]):
                problems.append(f"{label}: {field} must be a key")
        if kind == "style":
            styles.add(key)
            if "revision" in item and item["revision"] is not None and not is_key(item["revision"]):
                problems.append(f"{label}: revision must be a key such as 'v01'")
        elif item.get("revision") is not None and not is_key(item.get("revision")):
            problems.append(f"{label}: revision must be a key")
    for item in items:
        if isinstance(item, dict) and item.get("style") is not None and item["style"] not in styles:
            problems.append(f"card {item.get('id')}: style {item['style']!r} is not a style card of this board")
    selected = board.get("selected_style")
    if selected is not None and selected not in styles:
        problems.append(f"selected_style {selected!r} is not a style card of this board")
    return problems


def register_problems(register, board=None):
    if not isinstance(register, dict):
        return ["the register must be a JSON object"]
    problems = []
    if register.get("schema_version") != 1:
        problems.append("schema_version must be 1")
    characters = register.get("characters")
    if not isinstance(characters, list):
        return problems + ["characters must be a list"]
    cards = None
    if isinstance(board, dict) and isinstance(board.get("items"), list):
        cards = {item.get("id") for item in board["items"] if isinstance(item, dict)}
    cast = {}
    for index, character in enumerate(characters, 1):
        if not isinstance(character, dict):
            problems.append(f"character {index}: must be an object")
            continue
        key = character.get("id")
        label = key if isinstance(key, str) else f"character {index}"
        if not is_key(key):
            problems.append(f"{label}: id must be lowercase letters, digits and hyphens")
        elif key in cast:
            problems.append(f"{label}: the id is used twice")
        if not is_text(character.get("name")):
            problems.append(f"{label}: name is missing")
        for field in ("description", "prompt"):
            if field in character and not isinstance(character[field], str):
                problems.append(f"{label}: {field} must be text")
        states = character.get("states")
        if not isinstance(states, list) or not states:
            problems.append(f"{label}: needs at least one state (the base state is 'default')")
            states = []
        found = set()
        for state in states:
            if not isinstance(state, dict):
                problems.append(f"{label}: a state must be an object")
                continue
            state_id = state.get("id")
            if not is_key(state_id):
                problems.append(f"{label}: state id {state_id!r} must be a key")
            elif state_id in found:
                problems.append(f"{label}/{state_id}: the state id is used twice")
            found.add(state_id)
            for field in ("description", "prompt"):
                if field in state and not isinstance(state[field], str):
                    problems.append(f"{label}/{state_id}: {field} must be text")
            reference = state.get("reference_item")
            if reference is not None:
                if not is_key(reference):
                    problems.append(f"{label}/{state_id}: reference_item must be a card id")
                elif cards is not None and reference not in cards:
                    problems.append(f"{label}/{state_id}: reference_item {reference} is not a card on the board")
        if isinstance(key, str):
            cast[key] = found
    scenes = register.get("scenes", {})
    if not isinstance(scenes, dict):
        return problems + ["scenes must be an object keyed by scene ID"]
    for scene, data in scenes.items():
        if not isinstance(data, dict):
            problems.append(f"{scene}: must be an object")
            continue
        for field in ("visible", "mentioned"):
            entries = data.get(field, [])
            if not isinstance(entries, list):
                problems.append(f"{scene}: {field} must be a list")
                continue
            for entry in entries:
                if not isinstance(entry, dict):
                    problems.append(f"{scene}: a {field} entry must be an object")
                    continue
                character, state = entry.get("character"), entry.get("state")
                if character not in cast or state not in cast[character]:
                    problems.append(f"{scene}: {field} names an unknown character/state {character}/{state}")
    return problems
