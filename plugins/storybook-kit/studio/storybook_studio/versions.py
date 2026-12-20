"""Manuscript versions per language, the text of a built edition, and scene diffs.

Pure functions over paths: no routes here. Text is compared as the reader hears it,
the way the Kit's approval digest reads it (`story_text.parse_manuscript`): link
syntax, emphasis and line wrapping are ignored.
"""

import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from html import escape
from html.parser import HTMLParser
from pathlib import Path

from . import kit

VERSION_FILE = re.compile(r"v(\d+)(?:\.([a-z]{2,3}(?:-[A-Za-z0-9]+)*))?\.(?:md|txt)")
SCENE_ID = re.compile(r"S[0-9]+")


@dataclass
class Version:
    path: Path
    name: str
    number: int


def versions(folder: Path, current: Path, tag: str, primary: bool, primary_tag: str) -> list[Version]:
    """Numbered manuscript files of one language in the folder of its current manuscript."""
    directory = current.parent
    found = []
    if not directory.is_dir() or directory.is_symlink():
        return []
    for path in directory.iterdir():
        match = VERSION_FILE.fullmatch(path.name)
        if not match or path.is_symlink() or not path.is_file():
            continue
        if not path.resolve().is_relative_to(folder):
            continue
        language = match[2]
        if primary and language not in (None, primary_tag or None):
            continue
        if not primary and language != tag:
            continue
        found.append(Version(path=path.resolve(), name=path.name, number=int(match[1])))
    found.sort(key=lambda version: (version.number, version.name))
    if current.resolve() not in {version.path for version in found}:
        found.append(Version(path=current.resolve(), name=current.name, number=10**6))
    return found


def manuscript_scenes(path: Path) -> dict | None:
    """{scene ID: {heading, paragraphs}} as read aloud, or None if the file has no scenes."""
    try:
        book = kit.parse_manuscript(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError):
        return None
    scenes = {}
    for scene in book["scenes"]:
        if not scene["id"]:
            continue
        scenes[scene["id"]] = {
            "heading": " ".join(scene["heading"].split()),
            "paragraphs": [" ".join(p.split()) for p in scene["paragraphs"] if p.strip()],
        }
    return scenes or None


class EditionText(HTMLParser):
    """Scene sections of a Kit HTML edition: `<section id="S01"><h2>…</h2><p>…</p>`."""

    SKIP = {"figure", "nav", "header", "script", "style", "title", "head"}

    def __init__(self):
        super().__init__()
        self.scenes: dict[str, dict] = {}
        self.scene = None
        self.depth = 0
        self.skip = 0
        self.target = None
        self.buffer: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
            return
        if tag == "section":
            identifier = dict(attrs).get("id") or ""
            if SCENE_ID.fullmatch(identifier):
                self.scene = {"heading": "", "paragraphs": []}
                self.scenes[identifier] = self.scene
                self.depth = 0
            elif self.scene is not None:
                self.depth += 1
        elif self.scene is not None and not self.skip and tag in {"h2", "p"}:
            self.target = tag
            self.buffer = []

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "section" and self.scene is not None:
            if self.depth:
                self.depth -= 1
            else:
                self.scene = None
        elif tag == self.target and self.scene is not None:
            text = " ".join("".join(self.buffer).split())
            if tag == "h2":
                self.scene["heading"] = text
            elif text:
                self.scene["paragraphs"].append(kit.read_aloud(text))
            self.target = None

    def handle_data(self, data):
        if self.target and not self.skip:
            self.buffer.append(data)


def edition_scenes(html: Path | None, manifest: Path | None) -> dict | None:
    """Scenes of a built edition: from its edition.json when there is one, else its HTML."""
    if manifest is not None:
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            scenes = {
                entry["id"]: {
                    "heading": " ".join(str(entry.get("heading", "")).split()),
                    "paragraphs": [
                        kit.read_aloud(str(p)) for p in entry.get("paragraphs", []) if str(p).strip()
                    ],
                }
                for entry in data.get("scenes", [])
                if isinstance(entry, dict) and SCENE_ID.fullmatch(str(entry.get("id", "")))
            }
            if scenes:
                return scenes
        except (OSError, ValueError, AttributeError, TypeError):
            pass
    if html is None:
        return None
    try:
        parser = EditionText()
        parser.feed(html.read_text(encoding="utf-8-sig"))
        parser.close()
    except (OSError, UnicodeDecodeError):
        return None
    return parser.scenes or None


def differing(a: dict, b: dict) -> list[str]:
    """Scene IDs whose heading or paragraphs differ, or that only one side has."""
    order = list(dict.fromkeys([*a, *b]))
    return [scene for scene in order if a.get(scene) != b.get(scene)]


def freshness(current: Path | None, html: Path | None, manifest: Path | None) -> dict:
    """Does the built edition tell the same story as the current manuscript?"""
    if current is None or (html is None and manifest is None):
        return {"status": "unknown", "scenes": [], "reason": "nothing to compare"}
    now = manuscript_scenes(current)
    built = edition_scenes(html, manifest)
    if now is None or built is None:
        side = "current manuscript" if now is None else "built edition"
        return {"status": "unknown", "scenes": [], "reason": f"no scene text in the {side}"}
    changed = differing(now, built)
    return {"status": "differs" if changed else "same", "scenes": changed, "total": len(now)}


def built_version(found: list[Version], html: Path | None, manifest: Path | None) -> str | None:
    """The newest manuscript version whose words equal the built edition, if any."""
    built = edition_scenes(html, manifest)
    if built is None:
        return None
    for version in reversed(found):
        if manuscript_scenes(version.path) == built:
            return version.name
    return None


# Word-level diff ---------------------------------------------------------------


def word_diff(old: str, new: str) -> tuple[str, str]:
    """Both sides as HTML with removed words in <del> and added words in <ins>."""
    a, b = old.split(), new.split()
    left, right = [], []
    for operation, i1, i2, j1, j2 in SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        before = escape(" ".join(a[i1:i2]))
        after = escape(" ".join(b[j1:j2]))
        if operation == "equal":
            left.append(before)
            right.append(after)
            continue
        if before:
            left.append(f"<del>{before}</del>")
        if after:
            right.append(f"<ins>{after}</ins>")
    return " ".join(left), " ".join(right)


def paragraph_pairs(old: list[str], new: list[str]) -> list[tuple[str | None, str | None]]:
    """Align paragraphs: equal ones pair up, changed blocks pair in order."""
    pairs = []
    for operation, i1, i2, j1, j2 in SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if operation == "equal":
            pairs.extend((p, p) for p in old[i1:i2])
            continue
        left, right = old[i1:i2], new[j1:j2]
        for index in range(max(len(left), len(right))):
            pairs.append(
                (left[index] if index < len(left) else None, right[index] if index < len(right) else None)
            )
    return pairs
