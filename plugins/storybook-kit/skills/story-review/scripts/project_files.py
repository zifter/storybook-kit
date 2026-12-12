"""Read the versioned inputs to a book build."""

import json
import re
from pathlib import PurePosixPath

# BCP 47 language[-Script][-REGION][-variant] in canonical case (see catalog.md).
LANGUAGE = re.compile(
    r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?"
    r"(?:-(?:[a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*"
)
SCENE_HEADING = re.compile(r"^#{1,6}[ \t]+(S[0-9]+)\b", re.MULTILINE)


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


def translations(project):
    """Return the manifest's translation entries ([] for a single-language book)."""
    entries = project.get("translations", [])
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise ValueError("project.translations must be a list of objects")
    return entries


def translation(project, language):
    """Return the translation entry for a language tag or raise ValueError."""
    if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
        raise ValueError(f"Invalid language tag: {language!r}")
    for entry in translations(project):
        if entry.get("language") == language:
            return entry
    raise ValueError(f"No translation with language {language!r}")


def scene_ids(text):
    """Scene IDs in manuscript heading order."""
    return SCENE_HEADING.findall(text)
