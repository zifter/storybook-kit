"""Storybook Studio server tests (need the Studio dependencies; see .github/workflows/ci.yml).

Run: uv run --no-project --python 3.11 --with-requirements <(uv export --script
plugins/storybook-kit/studio/studio.py --no-hashes) --with httpx==0.28.1
python -B -m unittest discover -s tests/studio -v
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "plugins/storybook-kit/studio"
SKILLS = ROOT / "plugins/storybook-kit/skills"
sys.path.insert(0, str(STUDIO))

from fastapi.testclient import TestClient  # noqa: E402

from storybook_studio.app import app  # noqa: E402

# Smallest valid PNG (1x1), so the Kit's store_image.py accepts it.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082"
)


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def write_project(root: Path, slug: str, title: str, artifacts: dict, **extra) -> Path:
    folder = root / slug
    folder.mkdir()
    write_json(
        folder / "project.json",
        {"schema_version": 1, "id": slug, "title": title, "artifacts": artifacts, **extra},
    )
    return folder


def store(folder: Path, data: bytes, suffix: str = ".png") -> dict:
    digest = hashlib.sha256(data).hexdigest()
    path = folder / "assets/images" / f"{digest}{suffix}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {"path": path.relative_to(folder).as_posix(), "sha256": digest}


def receipt(folder: Path, job: str, number: int, status: str, result=None, **extra) -> str:
    relative = f"renders/{job}/attempts/v{number:02d}.json"
    data = {
        "schema_version": 1,
        "fingerprint": "f" * 64,
        "generator": "test-gen",
        "backend": "test",
        "settings": {},
        "prompt": f"scenes/{job.upper()}/attempts/v{number:02d}/prompt.md",
        "prompt_sha256": "0" * 64,
        "inputs": [],
        "style_used": {"id": "ink", "revision": "v01"},
        "status": status,
        "created_at": "2026-12-01T00:00:00+00:00",
        **extra,
    }
    if result:
        data["result"] = result
    write_json(folder / relative, data)
    return relative


class StudioCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.previous = os.environ.get("STORYBOOK_STUDIO_LIBRARY")
        os.environ["STORYBOOK_STUDIO_LIBRARY"] = str(self.root)
        self.client = TestClient(app)

    def tearDown(self):
        if self.previous is None:
            os.environ.pop("STORYBOOK_STUDIO_LIBRARY", None)
        else:
            os.environ["STORYBOOK_STUDIO_LIBRARY"] = self.previous
        self.tmp.cleanup()


class LibraryTest(StudioCase):
    def test_lists_ready_books_drafts_and_broken_manifests(self):
        self.assertIn("No books yet", self.client.get("/").text)
        ready = write_project(self.root, "island", "Island", {"preview": "edition.html"})
        (ready / "edition.html").write_text("<p>Chapter 1</p>", encoding="utf-8")
        (self.root / "unmanaged").mkdir()
        write_project(self.root, "draft", "<New book>", {})
        (self.root / "broken").mkdir()
        (self.root / "broken/project.json").write_text("{", encoding="utf-8")

        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Island", page.text)
        self.assertIn("Edition available", page.text)
        self.assertIn("&lt;New book&gt;", page.text)
        self.assertIn("No edition yet", page.text)
        self.assertIn("broken", page.text)
        self.assertNotIn("unmanaged", page.text)
        self.assertNotIn("/editor", page.text)
        self.assertIn("No book materials yet", self.client.get("/storybook/draft").text)
        reading = self.client.get("/storybook/island/view/preview").text
        self.assertIn('<article class="edition-reading"><p>Chapter 1</p></article>', reading)
        self.assertNotIn("<iframe", reading)
        raw = self.client.get("/storybook/island/files/preview")
        self.assertEqual(raw.text, "<p>Chapter 1</p>")
        self.assertIn("sandbox", raw.headers["Content-Security-Policy"])

    def test_serves_only_declared_files_inside_the_book(self):
        first = write_project(self.root, "first", "First", {"manuscript": "story.md"})
        (first / "story.md").write_text("Manuscript text", encoding="utf-8")
        second = write_project(self.root, "second", "Second", {"manuscript": "story.md"})
        (second / "story.md").symlink_to(first / "story.md")
        write_project(self.root, "third", "Third", {"manuscript": "../first/story.md"})
        self.assertIn(">Manuscript text</p>", self.client.get("/storybook/first/files/manuscript").text)
        self.assertEqual(self.client.get("/storybook/first/files/extra").status_code, 404)
        self.assertEqual(self.client.get("/storybook/second/files/manuscript").status_code, 422)
        self.assertEqual(self.client.get("/storybook/third/files/manuscript").status_code, 422)
        self.assertEqual(
            self.client.get("/storybook/first/materials/../third/project.json").status_code, 404
        )

    def test_text_edit_saves_a_new_version_and_comments_go_to_studio_folder(self):
        folder = write_project(self.root, "tale", "Tale", {"manuscript": "manuscript/v01.md"})
        (folder / "manuscript").mkdir()
        (folder / "manuscript/v01.md").write_text("# Tale\n\nOne.\n\nTwo.\n", encoding="utf-8")
        snapshot = self.client.get("/storybook/tale/workspace/text/manuscript").json()
        saved = self.client.put(
            "/storybook/tale/workspace/text/manuscript/paragraph/4",
            json={"expected_revision": snapshot["revision"], "text": "Two, revised."},
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        project = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(project["artifacts"]["manuscript"], "manuscript/v02.md")
        self.assertIn("Two, revised.", (folder / "manuscript/v02.md").read_text(encoding="utf-8"))
        self.assertIn("Two.", (folder / "manuscript/v01.md").read_text(encoding="utf-8"))
        stale = self.client.put(
            "/storybook/tale/workspace/text/manuscript/paragraph/4",
            json={"expected_revision": snapshot["revision"], "text": "Again."},
        )
        self.assertEqual(stale.status_code, 409)
        comment = self.client.post(
            "/storybook/tale/workspace/comments",
            json={"id": str(uuid.uuid4()), "artifact": "manuscript/v02.md", "text": "Nice"},
        )
        self.assertEqual(comment.status_code, 201, comment.text)
        stored = json.loads((folder / "studio/comments.json").read_text(encoding="utf-8"))
        self.assertEqual(stored["comments"][0]["artifact"], "manuscript/v02.md")

    def test_artbook_selection_and_comment_go_to_the_board_review(self):
        folder = write_project(self.root, "art", "Art", {"artbook_board": "artbook/board.json"})
        (folder / "artbook").mkdir()
        (folder / "artbook/a.png").write_bytes(PNG)
        write_json(
            folder / "artbook/board.json",
            {
                "schema_version": 1,
                "version": "v01",
                "items": [
                    {"id": "ink", "kind": "style", "title": "Ink", "image": "artbook/a.png"},
                    {"id": "wash", "kind": "style", "title": "Wash", "image": "artbook/a.png"},
                ],
            },
        )
        self.assertIn("Select style", self.client.get("/storybook/art/artbook").text)
        chosen = self.client.put(
            "/storybook/art/artbook/items/wash/selection",
            json={"board_version": "v01", "previous": None},
        )
        self.assertEqual(chosen.json(), {"selected_style": "wash"})
        self.client.post(
            "/storybook/art/artbook/items/ink/comments",
            json={"board_version": "v01", "id": str(uuid.uuid4()), "text": "Too dark"},
        )
        review = json.loads((folder / "artbook/reviews/v01.json").read_text(encoding="utf-8"))
        self.assertEqual(review["selected_style"], "wash")
        self.assertEqual(review["comments"][0]["text"], "Too dark")


class VariantsTest(StudioCase):
    def make_book(self):
        folder = write_project(
            self.root,
            "duck",
            "Duck",
            {"manuscript": "manuscript.md", "render_inventory": "artbook/render-inventory.json"},
            scene_order=["S02", "S01"],
        )
        (folder / "manuscript.md").write_text(
            "# Duck\n\n## S01 | Egg | An egg\n\nText.\n\n## S02 | Pond | A pond\n\nMore.\n",
            encoding="utf-8",
        )
        (folder / "scenes/S01/attempts/v01").mkdir(parents=True)
        (folder / "scenes/S01/attempts/v01/prompt.md").write_text("Prompt", encoding="utf-8")
        (folder / "scenes/S01/attempts/v02").mkdir(parents=True)
        (folder / "scenes/S01/spec-v01.md").write_text("## S01 spec\n\nAn egg.", encoding="utf-8")
        first = store(folder, PNG)
        second = store(folder, PNG + b"\x00", ".png")
        self.v01 = receipt(folder, "s01", 1, "succeeded", first)
        self.v02 = receipt(folder, "s01", 2, "succeeded", second)
        self.v03 = receipt(folder, "s01", 3, "failed", error="refused")
        self.first, self.second = first, second
        write_json(
            folder / "artbook/render-inventory.json",
            {
                "schema_version": 1,
                "assets": [
                    {"id": "s01", "kind": "scene", "selected": {"image": first["path"], "attempt": self.v01}},
                    {"id": "cover", "kind": "cover"},
                ],
            },
        )
        return folder

    def test_lists_scenes_in_reading_order_with_variant_counts(self):
        self.make_book()
        scenes = self.client.get("/storybook/duck/api/scenes").json()["scenes"]
        self.assertEqual([s["scene"] for s in scenes], ["S02", "S01"])
        s01 = scenes[1]
        self.assertEqual(s01["variants"], 3)
        self.assertEqual(s01["compositions"], 2)
        self.assertEqual(s01["selected_image"], self.first["path"])
        self.assertIn("Render variants", self.client.get("/storybook/duck/scenes").text)

    def test_scene_lists_every_receipt_spec_and_selection(self):
        self.make_book()
        data = self.client.get("/storybook/duck/api/scenes/S01").json()
        self.assertEqual(data["spec"], "scenes/S01/spec-v01.md")
        by = {v["receipt"]: v for v in data["variants"]}
        self.assertEqual(list(by), [self.v01, self.v02, self.v03])
        self.assertTrue(by[self.v01]["selected"])
        self.assertFalse(by[self.v02]["selected"])
        self.assertTrue(by[self.v02]["verified"])
        self.assertEqual(by[self.v03]["status"], "failed")
        self.assertIsNone(by[self.v03]["image"])
        self.assertEqual(by[self.v01]["composition"], "scenes/S01/attempts/v01")
        compositions = {c["version"]: c["receipts"] for c in data["compositions"]}
        self.assertEqual(compositions, {"v01": [self.v01], "v02": [self.v02]})
        page = self.client.get("/storybook/duck/scenes/S01").text
        self.assertIn("Select S01 v02 for the next build", page)
        self.assertIn("An egg.", page)
        self.assertEqual(self.client.get("/storybook/duck/scenes/X1").status_code, 404)

    def test_selection_writes_the_render_inventory_used_by_build_edition(self):
        folder = self.make_book()
        url = "/storybook/duck/api/scenes/S01/selection"
        stale = self.client.put(url, json={"receipt": self.v02, "previous": None})
        self.assertEqual(stale.status_code, 409)
        failed = self.client.put(url, json={"receipt": self.v03, "previous": self.first["path"]})
        self.assertEqual(failed.status_code, 422)
        other = self.client.put(url, json={"receipt": "renders/s02/attempts/v01.json"})
        self.assertEqual(other.status_code, 422)
        chosen = self.client.put(url, json={"receipt": self.v02, "previous": self.first["path"]})
        self.assertEqual(chosen.status_code, 200, chosen.text)
        inventory = json.loads(
            (folder / "artbook/render-inventory.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            inventory["assets"][0],
            {"id": "s01", "kind": "scene", "selected": {"image": self.second["path"], "attempt": self.v02}},
        )
        self.assertEqual(inventory["assets"][1], {"id": "cover", "kind": "cover"})
        again = self.client.put(url, json={"receipt": self.v02, "previous": None})
        self.assertFalse(again.json()["changed"])
        # The Kit's own reader picks the new selection.
        sys.path.insert(0, str(SKILLS / "story-review/scripts"))
        import build_edition

        project = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        selected = build_edition.scene_images(folder, project["artifacts"])
        self.assertEqual(selected["S01"], self.second["path"])

    def test_selection_creates_the_inventory_when_the_book_has_none(self):
        folder = write_project(self.root, "new", "New", {})
        image = store(folder, PNG)
        path = receipt(folder, "s03", 1, "succeeded", image)
        response = self.client.put(
            "/storybook/new/api/scenes/S03/selection", json={"receipt": path, "previous": None}
        )
        self.assertEqual(response.status_code, 200, response.text)
        project = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(project["artifacts"]["render_inventory"], "artbook/render-inventory.json")
        inventory = json.loads((folder / "artbook/render-inventory.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["assets"][0]["selected"]["attempt"], path)

    def test_selection_rejects_an_image_that_does_not_match_its_receipt(self):
        folder = self.make_book()
        (folder / self.second["path"]).write_bytes(b"changed")
        response = self.client.put(
            "/storybook/duck/api/scenes/S01/selection",
            json={"receipt": self.v02, "previous": self.first["path"]},
        )
        self.assertEqual(response.status_code, 422)

    def test_comment_on_a_variant_is_a_scene_comment_on_its_receipt(self):
        folder = self.make_book()
        response = self.client.post(
            "/storybook/duck/workspace/comments",
            json={"id": str(uuid.uuid4()), "artifact": self.v02, "scene": "S01", "text": "Too dark"},
        )
        self.assertEqual(response.status_code, 201, response.text)
        stored = json.loads((folder / "studio/comments.json").read_text(encoding="utf-8"))
        self.assertEqual(stored["comments"][0]["artifact"], self.v02)
        self.assertEqual(stored["comments"][0]["scene"], "S01")
        plan = self.client.post(
            "/storybook/duck/workspace/comments",
            json={"id": str(uuid.uuid4()), "artifact": "artbook/render-inventory.json", "text": "x"},
        )
        self.assertEqual(plan.status_code, 422)

    def test_records_made_by_the_kit_scripts_show_up_as_variants(self):
        folder = write_project(self.root, "kit", "Kit", {})
        (folder / "prompt.md").write_text("A pond at dawn", encoding="utf-8")
        write_json(
            folder / "renders/plan.json",
            {
                "schema_version": 1,
                "jobs": [{"id": "s01", "generator": "host", "prompt": "prompt.md", "inputs": []}],
            },
        )
        image = folder.parent / "candidate.png"
        image.write_bytes(PNG)
        script = SKILLS / "story-imagegen/scripts/record_attempt.py"
        subprocess.run(
            [sys.executable, "-B", str(script), str(folder), "s01", "--image", str(image)],
            check=True,
            capture_output=True,
        )
        data = self.client.get("/storybook/kit/api/scenes/S01").json()
        self.assertEqual(len(data["variants"]), 1)
        self.assertTrue(data["variants"][0]["verified"])


class TranslationsTest(StudioCase):
    def make_book(self):
        folder = write_project(
            self.root,
            "ticket",
            "The Last Ticket",
            {"manuscript": "manuscript/v01.md", "edition": "editions/v01/edition.json"},
            language="en",
            translations=[
                {
                    "language": "ru",
                    "title": "Последний билет",
                    "manuscript": "manuscript/v01.ru.md",
                    "edition": "editions/v01/edition.ru.json",
                },
                {"language": "de", "title": "Das letzte Ticket", "manuscript": "missing.md"},
            ],
        )
        (folder / "manuscript").mkdir()
        (folder / "manuscript/v01.md").write_text("# Ticket\n\nRain.\n", encoding="utf-8")
        (folder / "manuscript/v01.ru.md").write_text("# Билет\n\nДождь.\n", encoding="utf-8")
        edition = folder / "editions/v01"
        edition.mkdir(parents=True)
        (edition / "index.html").write_text("<p>English edition</p>", encoding="utf-8")
        (edition / "index.ru.html").write_text("<p>Русское издание</p>", encoding="utf-8")
        write_json(edition / "edition.json", {"schema_version": 1, "html": "index.html"})
        write_json(edition / "edition.ru.json", {"schema_version": 1, "html": "index.ru.html"})
        return folder

    def test_library_shows_the_languages(self):
        self.make_book()
        self.assertIn("EN · RU", self.client.get("/").text)

    def test_manuscript_language_switch(self):
        self.make_book()
        primary = self.client.get("/storybook/ticket/files/manuscript").text
        self.assertIn("Rain.", primary)
        self.assertIn('class="language-switch"', primary)
        self.assertIn('href="/storybook/ticket/files/manuscript?lang=ru"', primary)
        self.assertNotIn("lang=de", primary)
        russian = self.client.get("/storybook/ticket/files/manuscript?lang=ru").text
        self.assertIn("Дождь.", russian)
        self.assertIn('data-lang="ru"', russian)
        self.assertEqual(self.client.get("/storybook/ticket/files/manuscript?lang=fr").status_code, 404)
        self.assertEqual(self.client.get("/storybook/ticket/files/manuscript?lang=de").status_code, 404)

    def test_edition_language_switch(self):
        self.make_book()
        english = self.client.get("/storybook/ticket/view/preview").text
        self.assertIn("English edition", english)
        self.assertIn('href="/storybook/ticket/view/preview?lang=ru"', english)
        russian = self.client.get("/storybook/ticket/view/preview?lang=ru").text
        self.assertIn("Русское издание", russian)
        self.assertIn('<article class="edition-reading" lang="ru">', russian)

    def test_editing_a_translation_updates_its_manifest_entry(self):
        folder = self.make_book()
        base = "/storybook/ticket/workspace/text/manuscript"
        snapshot = self.client.get(f"{base}?lang=ru").json()
        self.assertIn("Дождь.", snapshot["text"])
        saved = self.client.put(
            f"{base}/paragraph/2?lang=ru",
            json={"expected_revision": snapshot["revision"], "text": "Ливень."},
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.json()["url"], "/storybook/ticket/files/manuscript?lang=ru")
        project = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(project["translations"][0]["manuscript"], "manuscript/v02.ru.md")
        self.assertEqual(project["artifacts"]["manuscript"], "manuscript/v01.md")
        self.assertIn("Ливень.", (folder / "manuscript/v02.ru.md").read_text(encoding="utf-8"))

    def test_book_without_translations_has_no_switch(self):
        folder = write_project(self.root, "solo", "Solo", {"manuscript": "m.md"})
        (folder / "m.md").write_text("Text", encoding="utf-8")
        self.assertNotIn("language-switch", self.client.get("/storybook/solo/files/manuscript").text)


class LauncherTest(unittest.TestCase):
    def test_launcher_refuses_a_missing_library(self):
        result = subprocess.run(
            [sys.executable, "-B", str(STUDIO / "studio.py"), "--library", "/nonexistent/lib"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("No library folder", result.stderr)

    def test_server_binds_to_loopback_only(self):
        text = (STUDIO / "studio.py").read_text(encoding="utf-8")
        self.assertIn('HOST = "127.0.0.1"', text)
        self.assertNotIn("--host", text)


if __name__ == "__main__":
    unittest.main()
