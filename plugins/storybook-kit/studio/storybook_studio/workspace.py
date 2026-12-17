"""File-backed comments and text revisions for a Storybook Kit book."""

import json
import re
from contextlib import contextmanager
from datetime import UTC, datetime
from fcntl import LOCK_EX, flock
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, model_validator

EDITABLE = {"brief", "manuscript", "artbook", "references"}


class TextAnchor(BaseModel):
    paragraph: int = Field(ge=1)
    start: int = Field(ge=0)
    exact: str = Field(min_length=1, max_length=4000)
    prefix: str = Field(default="", max_length=32)
    suffix: str = Field(default="", max_length=32)


class NewComment(BaseModel):
    id: UUID
    artifact: str = Field(max_length=1024)
    scene: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$", max_length=80)
    text: str = Field(min_length=1, max_length=4000)
    anchor: TextAnchor | None = None

    @model_validator(mode="after")
    def check_target(self):
        if self.anchor and (self.scene or not self.anchor.exact.strip()):
            raise ValueError("A comment targets either one text quote or one scene")
        return self


class TextEdit(BaseModel):
    expected_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    text: str = Field(max_length=1_000_000)


class TitleEdit(BaseModel):
    expected_title: str = Field(max_length=1000)
    title: str = Field(min_length=1, max_length=200)


def state_dir(folder: Path) -> Path:
    directory = folder / "studio"
    if directory.is_symlink():
        raise ValueError("The studio folder must be inside the book")
    return directory


@contextmanager
def lock_workspace(folder: Path):
    directory = state_dir(folder)
    directory.mkdir(exist_ok=True)
    lock = directory / "workspace.lock"
    if lock.is_symlink():
        raise ValueError("Invalid lock file path")
    with lock.open("a") as file:
        flock(file, LOCK_EX)
        yield


def atomic_write(path: Path, data: bytes):
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def write_json(path: Path, value) -> None:
    atomic_write(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def read_comments(folder: Path) -> list[dict]:
    file = state_dir(folder) / "comments.json"
    if file.is_symlink():
        raise ValueError("The comments file must be inside the book")
    if not file.exists():
        return []
    value = json.loads(file.read_text(encoding="utf-8"))
    return value["comments"]


def add_comment(folder: Path, payload: NewComment, artifact: Path):
    text = payload.text.strip()
    if not text:
        raise ValueError("Write a comment")
    with lock_workspace(folder):
        comments = read_comments(folder)
        entry = {
            "id": str(payload.id),
            "artifact": artifact.relative_to(folder).as_posix(),
            "scene": payload.scene,
            "text": text,
        }
        if payload.anchor:
            entry["anchor"] = payload.anchor.model_dump()
        for previous in comments:
            if previous["id"] == entry["id"]:
                if any(previous.get(key) != value for key, value in entry.items()) or (
                    previous.get("anchor") != entry.get("anchor")
                ):
                    raise HTTPException(409, "This comment ID is already used")
                return previous
        entry["created_at"] = datetime.now(UTC).isoformat()
        comments.append(entry)
        write_json(state_dir(folder) / "comments.json", {"schema_version": 1, "comments": comments})
        return entry


def text_snapshot(path: Path) -> dict[str, str]:
    data = path.read_bytes()
    return {"text": data.decode("utf-8-sig"), "revision": sha256(data).hexdigest()}


def next_version(path: Path) -> Path:
    """`v01.md` -> `v02.md`; a translation keeps its language: `v01.ru.md` -> `v02.ru.md`."""
    match = re.fullmatch(r"(.*?v)(\d+)((?:\.[a-z]{2,3}(?:-[A-Za-z0-9]+)*)?)", path.stem)
    prefix = match[1] if match else path.stem + "-v"
    language = match[3] if match else ""
    index = int(match[2]) + 1 if match else 2
    while True:
        candidate = path.with_name(f"{prefix}{index:02d}{language}{path.suffix}")
        if not candidate.exists() and not candidate.is_symlink():
            return candidate
        index += 1


def save_text(folder: Path, path: Path, point, payload: TextEdit) -> Path:
    """Write the text as the next version next to `path` and `point` the manifest at it."""
    before = text_snapshot(path)
    if before["text"] == payload.text:
        return path
    if before["revision"] != payload.expected_revision:
        raise HTTPException(409, "The text has changed. Open the current version before saving.")
    manifest_path = folder / "project.json"
    if manifest_path.is_symlink():
        raise ValueError("The manifest must be inside the book folder")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    updated = next_version(path)
    atomic_write(updated, payload.text.encode())
    point(manifest, updated.relative_to(folder).as_posix())
    write_json(manifest_path, manifest)
    return updated
