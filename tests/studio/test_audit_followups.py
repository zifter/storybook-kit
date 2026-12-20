"""Studio against the 0.11.0 follow-ups of the skills audit and the Studio UX audit:
one board and register schema with the Kit (F23), one edition family when switching
language (F34), editable brief fields and renewal notes (F33), sized image previews and
a basic screen-reader pass. Uses the synthetic fixture library only."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SKILLS = ROOT / "plugins/storybook-kit/skills"
sys.path.insert(0, str(ROOT / "plugins/storybook-kit/studio"))
sys.path.insert(0, str(HERE))

from fastapi.testclient import TestClient  # noqa: E402
from fixture_library import BOOK, make_library, png, write  # noqa: E402

from storybook_studio import kit  # noqa: E402
from storybook_studio.app import app  # noqa: E402

PAGE = {"accept": "text/html"}


def links(html: str) -> list[str]:
    return [
        unquote(href.replace("&amp;", "&"))
        for href in re.findall(r'(?:href|src)="(/storybook/[^"#]*)', html)
    ]


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name).resolve()
        self.root = make_library(base / "library")
        self.book = self.root / BOOK
        self.cache = base / "cache"
        for name, value in (("STORYBOOK_STUDIO_LIBRARY", str(self.root)),
                            ("STORYBOOK_STUDIO_CACHE", str(self.cache))):
            previous = os.environ.get(name)
            os.environ[name] = value
            self.addCleanup(lambda n=name, p=previous: os.environ.pop(n, None) if p is None
                            else os.environ.__setitem__(n, p))
        self.client = TestClient(app)
        self.url = f"/storybook/{BOOK}"

    def manifest(self) -> dict:
        return json.loads((self.book / "project.json").read_text(encoding="utf-8"))

    def save_manifest(self, project: dict) -> None:
        write(self.book / "project.json", project)

    def board(self) -> tuple[Path, dict]:
        path = self.book / self.manifest()["artifacts"]["artbook_board"]
        return path, json.loads(path.read_text(encoding="utf-8"))

    def audit(self, *flags) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-B", str(SKILLS / "story-review/scripts/audit_project.py"), str(self.book),
             "--quiet", *flags],
            capture_output=True, text=True, check=False,
        )


class SharedSchemaTest(Case):
    """F23: a board or register the audit accepts is accepted by Studio, and the reverse."""

    def test_place_and_prop_cards_and_a_state_without_description_open_everywhere(self):
        path, board = self.board()
        write(self.book / "artbook/places/harbour.png", png(40, 30, (90, 120, 160)))
        write(self.book / "artbook/props/lantern.png", png(30, 40, (240, 200, 60)))
        board["items"] += [
            {"id": "harbour", "kind": "place", "title": "The harbour", "image": "artbook/places/harbour.png"},
            {"id": "lantern", "kind": "prop", "title": "The lantern", "image": "artbook/props/lantern.png"},
        ]
        write(path, board)
        register_path = self.book / "characters/index.json"
        register = json.loads(register_path.read_text(encoding="utf-8"))
        del register["characters"][1]["states"][0]["description"]
        write(register_path, register)
        self.assertEqual(kit.board_problems(board), [])
        self.assertEqual(kit.register_problems(register, board), [])
        artbook = self.client.get(f"{self.url}/artbook", headers=PAGE)
        self.assertEqual(artbook.status_code, 200, artbook.text[:300])
        self.assertIn("<h2>Places</h2>", artbook.text)
        self.assertIn("<h2>Props</h2>", artbook.text)
        cast = self.client.get(f"{self.url}/characters", headers=PAGE)
        self.assertEqual(cast.status_code, 200, cast.text[:300])
        self.assertIn("Pip · default", cast.text)
        done = self.audit("--require-references")
        self.assertNotIn("board:", done.stdout)
        self.assertNotIn("register:", done.stdout)

    def test_an_unknown_card_kind_is_rejected_by_both_with_the_same_reason(self):
        path, board = self.board()
        board["items"][0]["kind"] = "landscape"
        write(path, board)
        reason = kit.board_problems(board)[0]
        self.assertIn("kind 'landscape' must be one of", reason)
        page = self.client.get(f"{self.url}/artbook", headers=PAGE)
        self.assertEqual(page.status_code, 422)
        self.assertIn("must be one of", page.text)
        done = self.audit("--require-references")
        self.assertIn(f"references: board: {reason}", done.stdout)


class EditionFamilyTest(Case):
    """F34: with an external edition, every language reads that build; a separate
    preview is a draft."""

    def test_primary_reads_the_edition_family_and_the_preview_is_a_draft(self):
        write(self.book / "old-preview.html", "<h1>Old English preview</h1><p>Older words.</p>")
        project = self.manifest()
        project["artifacts"]["preview"] = "old-preview.html"
        self.save_manifest(project)
        english = self.client.get(f"{self.url}/view/preview", headers=PAGE).text
        self.assertIn("<code>editions/v01/index.html</code>", english)
        self.assertNotIn("Older words.", english)
        self.assertIn("<code>old-preview.html</code>", english)
        self.assertIn(f'href="{self.url}/view/preview?draft=1"', english)
        draft = self.client.get(f"{self.url}/view/preview?draft=1", headers=PAGE).text
        self.assertIn("<strong>Draft preview</strong>", draft)
        self.assertIn("Older words.", draft)
        russian = self.client.get(f"{self.url}/view/preview?lang=ru", headers=PAGE).text
        self.assertIn("<code>editions/v01/index.ru.html</code>", russian)

    def test_without_a_separate_preview_there_is_no_draft(self):
        self.assertEqual(self.client.get(f"{self.url}/view/preview?draft=1", headers=PAGE).status_code, 404)


class BriefEditingTest(Case):
    """F33: the brief's list fields get edit controls, and saving says what to renew."""

    def test_a_brief_field_in_a_list_can_be_edited(self):
        page = self.client.get(f"{self.url}/files/brief", headers=PAGE).text
        lines = re.findall(r'<li>\s*<p data-edit-line="(\d+)">', page)
        self.assertGreater(len(lines), 10, page[:2000])
        base = f"{self.url}/workspace/text/brief"
        snapshot = self.client.get(base).json()
        source = snapshot["text"].splitlines()
        line = next(i for i, text in enumerate(source) if text.startswith("- **Tone:**"))
        paragraph = self.client.get(f"{base}/paragraph/{line}?revision={snapshot['revision']}").json()
        self.assertEqual(paragraph["text"], "- **Tone:** warm, brave")
        self.assertTrue(any("confirmation" in item for item in paragraph["renew"]))
        saved = self.client.put(
            f"{base}/paragraph/{line}",
            json={"expected_revision": snapshot["revision"], "text": "- **Tone:** warm, brave, a little funny"},
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertTrue(saved.json()["renew"])
        project = self.manifest()
        self.assertEqual(project["artifacts"]["brief"], "brief/v02.md")
        self.assertIn("- **Tone:** warm, brave, a little funny\n",
                      (self.book / "brief/v02.md").read_text(encoding="utf-8"))

    def test_a_manuscript_edit_lists_the_approvals_and_translations_to_renew(self):
        base = f"{self.url}/workspace/text/manuscript"
        snapshot = self.client.get(base).json()
        line = next(i for i, text in enumerate(snapshot["text"].splitlines())
                    if text and not text.startswith("#"))
        paragraph = self.client.get(f"{base}/paragraph/{line}?revision={snapshot['revision']}").json()
        renew = " ".join(paragraph["renew"])
        self.assertIn("approval.py record", renew)
        self.assertIn("translation checks and approvals (ru)", renew)


class PreviewTest(Case):
    def test_a_preview_is_smaller_cached_outside_the_book_and_links_the_original(self):
        write(self.book / "artbook/wide.png", png(900, 300, (200, 180, 120)))
        before = sorted(p.relative_to(self.book) for p in self.book.rglob("*"))
        response = self.client.get(f"{self.url}/preview/320/artbook/wide.png")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "image/jpeg")
        from PIL import Image
        import io

        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.width, 320)
        self.assertTrue(any(self.cache.rglob("*.jpg")))
        self.assertEqual(sorted(p.relative_to(self.book) for p in self.book.rglob("*")), before)
        small = self.client.get(f"{self.url}/preview/1280/artbook/wide.png")
        self.assertEqual(small.headers["content-type"], "image/png")
        self.assertEqual(self.client.get(f"{self.url}/preview/333/artbook/wide.png").status_code, 404)
        self.assertEqual(self.client.get(f"{self.url}/preview/320/project.json").status_code, 404)
        self.assertGreaterEqual(self.client.get(f"{self.url}/preview/320/../other/x.png").status_code, 400)

    def test_scene_pages_use_previews_and_link_the_originals(self):
        page = self.client.get(f"{self.url}/scenes/S01", headers=PAGE).text
        self.assertIn(f'src="{self.url}/preview/', page)
        self.assertIn("srcset=", page)
        self.assertIn("?raw=1", page)


class AccessibilityParser(HTMLParser):
    """Collects what a screen reader needs from one page."""

    def __init__(self):
        super().__init__()
        self.lang = None
        self.h1 = 0
        self.main = 0
        self.ids = []
        self.images = []
        self.controls = []
        self.labels = set()
        self.label_depth = 0
        self.buttons = []
        self.links = []
        self.stack = []
        self.text = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "html":
            self.lang = attributes.get("lang")
        if tag == "h1":
            self.h1 += 1
        if tag == "main":
            self.main += 1
        if "id" in attributes:
            self.ids.append(attributes["id"])
        if tag == "label":
            self.label_depth += 1
            if attributes.get("for"):
                self.labels.add(attributes["for"])
        if tag == "img":
            self.images.append(attributes)
            for entry in self.stack:
                if entry[0] in ("a", "button") and attributes.get("alt"):
                    entry[2].append(attributes["alt"])
        if tag in ("input", "textarea", "select") and attributes.get("type") != "hidden":
            self.controls.append((attributes, self.label_depth > 0))
        if tag in ("a", "button") and tag not in ("img",):
            self.stack.append((tag, attributes, []))

    def handle_endtag(self, tag):
        if tag == "label":
            self.label_depth -= 1
        if tag in ("a", "button") and self.stack:
            kind, attributes, texts = self.stack.pop()
            name = attributes.get("aria-label") or attributes.get("title") or "".join(texts).strip()
            (self.buttons if kind == "button" else self.links).append((attributes, name))
            if self.stack:
                self.stack[-1][2].extend(texts)

    def handle_data(self, data):
        if self.stack:
            self.stack[-1][2].append(data)


class ScreenReaderPassTest(Case):
    def pages(self):
        seen, queue, pages = set(), ["/"], []
        while queue:
            url = queue.pop()
            if url in seen:
                continue
            seen.add(url)
            response = self.client.get(url, headers=PAGE)
            if response.status_code >= 400 or "text/html" not in response.headers.get("content-type", ""):
                continue
            if "raw=1" in url or "/materials/" in url:
                continue
            pages.append((url, response.text))
            queue.extend(link for link in links(response.text) if urlsplit(link).path)
        return pages

    def test_every_studio_page_has_a_language_one_heading_named_controls_and_alt_text(self):
        pages = self.pages()
        self.assertGreater(len(pages), 20)
        problems = []
        for url, html in pages:
            if "/standalone" in url:
                continue
            parser = AccessibilityParser()
            parser.feed(html)
            if parser.lang != "en":
                problems.append(f"{url}: <html lang> is {parser.lang!r}")
            if parser.main != 1:
                problems.append(f"{url}: {parser.main} <main> landmarks")
            if parser.h1 < 1:
                problems.append(f"{url}: no <h1>")
            duplicates = {key for key in parser.ids if parser.ids.count(key) > 1}
            if duplicates:
                problems.append(f"{url}: duplicate ids {sorted(duplicates)[:5]}")
            for image in parser.images:
                if "alt" not in image:
                    problems.append(f"{url}: <img src={image.get('src', '')[:60]}> has no alt")
            for attributes, labelled in parser.controls:
                if not (labelled or attributes.get("aria-label") or attributes.get("id") in parser.labels):
                    problems.append(f"{url}: a {attributes} control has no label")
            for kind, entries in (("button", parser.buttons), ("link", parser.links)):
                for attributes, name in entries:
                    if not name.strip():
                        problems.append(f"{url}: a {kind} {attributes} has no accessible name")
        self.assertEqual(problems, [])

    def test_the_library_link_is_current_only_on_the_library(self):
        self.assertIn('<a href="/" aria-current="page">Library</a>', self.client.get("/", headers=PAGE).text)
        book = self.client.get(self.url, headers=PAGE).text
        self.assertIn('<a href="/">Library</a>', book)
        self.assertEqual(book.count('aria-current="page"'), 1)


if __name__ == "__main__":
    unittest.main()
