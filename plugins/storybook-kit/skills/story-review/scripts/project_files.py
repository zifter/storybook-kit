"""Read the versioned inputs to a book build."""

import json
from pathlib import PurePosixPath


def project_path(root, relative):
    path = PurePosixPath(relative)
    target = (root / path).resolve()
    if (
        path.is_absolute()
        or ".." in path.parts
        or "\\" in relative
        or not target.is_relative_to(root)
    ):
        raise ValueError(f"Path lies outside the book: {relative}")
    return target


def read_project(root):
    project = json.loads((root / "project.json").read_text(encoding="utf-8"))
    if type(project.get("schema_version")) is not int or project["schema_version"] != 1:
        raise ValueError("Unsupported project schema")
    return project
