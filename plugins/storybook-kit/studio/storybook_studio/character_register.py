"""Character and state links published by Storybook Kit."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from .library import project_file

CharacterKey = Annotated[
    str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)
]


class State(BaseModel):
    id: CharacterKey
    description: str
    reference_item: CharacterKey | None = None


class Character(BaseModel):
    id: CharacterKey
    name: str
    description: str = ""
    states: list[State]


class Register(BaseModel):
    schema_version: Literal[1]
    characters: list[Character]


def state_card_path(folder: Path, character: Character, state: State) -> str | None:
    relative = f"characters/{character.id}/{state.id}.md"
    try:
        if project_file(folder, relative).suffix.lower() == ".md":
            return relative
    except (OSError, ValueError, RuntimeError):
        pass
    return None
