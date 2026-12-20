"""Character and state links published by Storybook Kit."""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from . import kit
from .library import project_file

CharacterKey = Annotated[
    str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)
]


class State(BaseModel):
    id: CharacterKey
    # Optional, as in the Kit's schema (board_schema.py): a state without its own
    # description shows the character's.
    description: str = ""
    reference_item: CharacterKey | None = None


class Character(BaseModel):
    id: CharacterKey
    name: str
    description: str = ""
    states: list[State]


class Register(BaseModel):
    schema_version: Literal[1]
    characters: list[Character]


def read_register(path: Path, board: dict | None = None) -> Register:
    """Validate with the Kit's shared schema first, so Studio accepts exactly what the
    audit and the prompt composer accept, then parse."""
    data = json.loads(path.read_text(encoding="utf-8"))
    problems = kit.register_problems(data, board)
    if problems:
        raise ValueError("The character register is invalid: " + "; ".join(problems[:5]))
    return Register.model_validate(data)


def state_card_path(folder: Path, character: Character, state: State) -> str | None:
    relative = f"characters/{character.id}/{state.id}.md"
    try:
        if project_file(folder, relative).suffix.lower() == ".md":
            return relative
    except (OSError, ValueError, RuntimeError):
        pass
    return None
