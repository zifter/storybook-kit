"""Regression cases for the external-assets edition built for websites."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins/storybook-kit/skills"
sys.path.insert(0, str(SKILLS / "story-review/scripts"))
import build_edition  # noqa: E402


def png(width, height):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\x00" + b"\x80" * width for _ in range(height)))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", pixels)
        + chunk(b"IEND", b"")
    )


def jpeg(width, height):
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof = b"\xff\xc2" + struct.pack(">HBHHB", 11, 8, height, width, 1) + b"\x01\x11\x00"
    return b"\xff\xd8" + app0 + b"\xff\xff" + sof + b"\xff\xda\x00\x02image data\xff\xd9"


def webp(kind, width, height):
    if kind == b"VP8X":
        data = b"\x00\x00\x00\x00" + (width - 1).to_bytes(3, "little") + (height - 1).to_bytes(3, "little")
    elif kind == b"VP8L":
        bits = (width - 1) | ((height - 1) << 14)
        data = b"\x2f" + bits.to_bytes(4, "little") + b"\x00"
    else:
        data = b"\x00\x00\x00\x9d\x01\x2a" + struct.pack("<HH", width, height)
    body = b"WEBP" + kind + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


class ImageSizeTests(unittest.TestCase):
    def test_reads_sizes_from_headers(self):
        cases = [
            (png(3, 2), "png", (3, 2)),
            (jpeg(640, 480), "jpeg", (640, 480)),
            (webp(b"VP8X", 1200, 900), "webp", (1200, 900)),
            (webp(b"VP8L", 17, 5), "webp", (17, 5)),
            (webp(b"VP8 ", 300, 200), "webp", (300, 200)),
        ]
        for data, media, size in cases:
            with self.subTest(media=media, size=size):
                self.assertEqual(build_edition.image_size(data, media), size)

    def test_unreadable_headers(self):
        for data, media in [
            (b"\xff\xd8\xff\xda\x00\x02\xff\xd9", "jpeg"),
            (b"\xff\xd8truncated", "jpeg"),
            (png(3, 2), "jpeg"),
            (b"\x89PNG\r\n\x1a\n", "png"),
            (b"RIFF\x00\x00\x00\x00WEBPVP8Z", "webp"),
        ]:
            with self.subTest(data=data[:12], media=media):
                self.assertIsNone(build_edition.image_size(data, media))


class EditionCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "book"
        self.write(
            "project.json",
            {
                "schema_version": 1,
                "id": "last-ticket",
                "title": "Fallback",
                "artifacts": {
                    "manuscript": "manuscript/v02.md",
                    "render_inventory": "inventory.json",
                },
            },
        )
        self.write(
            "manuscript/v02.md",
            "# The Last Ticket\nWritten by A.\n\n"
            "## S01 | Rain | A conductor in the rain\n\n"
            "[Conductor](../characters/c/default.md) loses a ticket.\n\n"
            "It flies away.\n\n"
            "## S02 | Square | A ticket over the square\n\n"
            "The wind & the ticket.\n",
        )
        self.write("characters/c/default.md", "# Conductor")
        self.jpeg = jpeg(640, 480)
        self.png = png(4, 3)
        self.write("assets/one.jpeg", self.jpeg)
        self.write("assets/two.png", self.png)
        self.inventory({"s01": "assets/one.jpeg", "s02": "assets/two.png"})

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, dict):
            content = json.dumps(content)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def inventory(self, images):
        self.write(
            "inventory.json",
            {
                "schema_version": 1,
                "assets": [
                    {"id": key, "kind": "scene", "selected": {"image": image}}
                    for key, image in images.items()
                ],
            },
        )

    def build(self, output, *flags):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(SKILLS / "story-review/scripts/build_edition.py"),
                str(self.root),
                "--external-assets",
                "--output",
                str(output),
                *flags,
            ],
            capture_output=True,
            text=True,
            check=False,
        )



class ExternalEditionTests(EditionCase):
    def test_writes_manifest_reader_and_image_files(self):
        output = self.root / "editions/v03"
        result = self.build(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            sorted(path.relative_to(output).as_posix() for path in output.rglob("*")),
            ["edition.json", "images", "images/S01.jpg", "images/S02.png", "index.html"],
        )
        self.assertEqual((output / "images/S01.jpg").read_bytes(), self.jpeg)
        self.assertEqual((output / "images/S02.png").read_bytes(), self.png)
        manifest = json.loads((output / "edition.json").read_text(encoding="utf-8"))
        # The source names the manuscript and the approval digest of its words.
        source = manifest.pop("source")
        self.assertEqual(source["manuscript"], "manuscript/v02.md")
        self.assertRegex(source["text_sha256"], "^[0-9a-f]{64}$")
        self.assertEqual(
            manifest,
            {
                "schema_version": 1,
                "id": "last-ticket",
                "title": "The Last Ticket",
                "credit": "Written by A.",
                "html": "index.html",
                "scenes": [
                    {
                        "id": "S01",
                        "heading": "Rain",
                        "alt": "A conductor in the rain",
                        "paragraphs": ["Conductor loses a ticket.", "It flies away."],
                        "image": "images/S01.jpg",
                        "width": 640,
                        "height": 480,
                    },
                    {
                        "id": "S02",
                        "heading": "Square",
                        "alt": "A ticket over the square",
                        "paragraphs": ["The wind & the ticket."],
                        "image": "images/S02.png",
                        "width": 4,
                        "height": 3,
                    },
                ],
            },
        )
        html = (output / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("data:image", html)
        self.assertNotIn("characters/", html)
        self.assertIn(
            '<img src="images/S01.jpg" width="640" height="480" '
            'alt="A conductor in the rain" loading="lazy" decoding="async">',
            html,
        )
        self.assertIn("The wind &amp; the ticket.", html)
        review = subprocess.run(
            [
                sys.executable,
                "-B",
                str(SKILLS / "story-review/scripts/review_html.py"),
                str(output / "index.html"),
                "--order",
                "S01",
                "S02",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(review.returncode, 0, review.stdout + review.stderr)

    def test_supports_webp_and_reader_template(self):
        self.write("assets/two.webp", webp(b"VP8X", 1600, 1200))
        self.inventory({"s01": "assets/one.jpeg", "s02": "assets/two.webp"})
        self.write("reader.html", "<title>{title}</title><ol>{navigation}</ol>{reading}")
        output = self.root.parent / "outside/edition"
        result = self.build(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        scenes = json.loads((output / "edition.json").read_text())["scenes"]
        self.assertEqual(
            [(s["image"], s["width"], s["height"]) for s in scenes],
            [("images/S01.jpg", 640, 480), ("images/S02.webp", 1600, 1200)],
        )
        self.assertTrue((output / "index.html").read_text().startswith("<title>The Last Ticket"))

    def test_refuses_existing_output(self):
        output = self.write("editions/v03/keep.txt", "keep").parent
        result = self.build(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(sorted(p.name for p in output.iterdir()), ["keep.txt"])
        self.assertEqual(list(output.parent.iterdir()), [output])

    def test_failed_build_leaves_nothing_behind(self):
        self.write("assets/two.png", b"\x89PNG\r\n\x1a\nnot a header")
        output = self.root / "editions/v03"
        result = self.build(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("S02", result.stderr)
        self.assertFalse((self.root / "editions").exists())

    def test_interrupted_write_removes_staging_directory(self):
        output = self.root / "editions/v03"
        with self.assertRaises(OSError):
            build_edition.write_directory(output, {"a": b"file", "a/b": b"needs a directory"})
        self.assertEqual(list((self.root / "editions").iterdir()), [])

    def test_preview_nulls_missing_illustration(self):
        self.inventory({"s01": "assets/one.jpeg", "s02": None})
        output = self.root / "editions/preview"
        self.assertNotEqual(self.build(output).returncode, 0)
        self.assertFalse(output.exists())
        result = self.build(output, "--preview")
        self.assertEqual(result.returncode, 0, result.stderr)
        scene = json.loads((output / "edition.json").read_text())["scenes"][1]
        self.assertEqual(
            (scene["id"], scene["image"], scene["width"], scene["height"]),
            ("S02", None, None, None),
        )
        self.assertNotIn('data-scene="S02"', (output / "index.html").read_text())
        self.assertEqual(sorted(p.name for p in (output / "images").iterdir()), ["S01.jpg"])


RU_MANUSCRIPT = (
    "# Последний билет\nПеревод Б.\n\n"
    "## S01 | Дождь | Кондуктор под дождём\n\n"
    "[Кондуктор](../characters/c/default.md) теряет билет.\n\n"
    "## S02 | Площадь | Билет над площадью\n\n"
    "Ветер и билет.\n"
)


class TranslationEditionTests(EditionCase):
    def setUp(self):
        super().setUp()
        project = json.loads((self.root / "project.json").read_text())
        project["language"] = "en"
        project["translations"] = [
            {
                "language": "ru",
                "title": "Последний билет",
                "summary": "Кондуктор теряет билет.",
                "translator": "Б.",
                "manuscript": "manuscript/v02.ru.md",
            }
        ]
        self.project = project
        self.write("project.json", project)
        self.write("manuscript/v02.ru.md", RU_MANUSCRIPT)

    def html(self, output, *flags):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(SKILLS / "story-review/scripts/build_edition.py"),
                str(self.root),
                "--output",
                str(output),
                *flags,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_one_directory_with_every_language_and_shared_images(self):
        output = self.root / "editions/v03"
        result = self.build(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            sorted(path.relative_to(output).as_posix() for path in output.rglob("*")),
            [
                "edition.json",
                "edition.ru.json",
                "images",
                "images/S01.jpg",
                "images/S02.png",
                "index.html",
                "index.ru.html",
            ],
        )
        primary = json.loads((output / "edition.json").read_text(encoding="utf-8"))
        russian = json.loads((output / "edition.ru.json").read_text(encoding="utf-8"))
        self.assertEqual(primary["language"], "en")
        self.assertEqual(
            primary["translations"], [{"language": "ru", "edition": "edition.ru.json"}]
        )
        self.assertEqual(
            (russian["schema_version"], russian["id"], russian["language"]),
            (1, "last-ticket", "ru"),
        )
        self.assertEqual(
            (russian["title"], russian["credit"], russian["html"]),
            ("Последний билет", "Перевод Б.", "index.ru.html"),
        )
        self.assertNotIn("translations", russian)
        self.assertEqual(
            [(s["id"], s["heading"], s["alt"], s["paragraphs"]) for s in russian["scenes"]],
            [
                ("S01", "Дождь", "Кондуктор под дождём", ["Кондуктор теряет билет."]),
                ("S02", "Площадь", "Билет над площадью", ["Ветер и билет."]),
            ],
        )
        strip = lambda scenes: [(s["image"], s["width"], s["height"]) for s in scenes]
        self.assertEqual(strip(russian["scenes"]), strip(primary["scenes"]))
        html = (output / "index.ru.html").read_text(encoding="utf-8")
        self.assertIn('<img src="images/S01.jpg"', html)
        self.assertIn("Ветер и билет.", html)
        self.assertNotIn("characters/", html)

    def test_translation_with_other_scenes_fails_without_output(self):
        self.write("manuscript/v02.ru.md", RU_MANUSCRIPT.split("## S02")[0])
        output = self.root / "editions/v03"
        result = self.build(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Translation ru", result.stderr)
        self.assertFalse((self.root / "editions").exists())

    def test_rejects_repeated_or_unsafe_language(self):
        for language in ("en", "../x", None):
            with self.subTest(language=language):
                self.project["translations"][0]["language"] = language
                self.write("project.json", self.project)
                output = self.root / "editions/bad"
                self.assertNotEqual(self.build(output).returncode, 0)
                self.assertFalse(output.exists())

    def test_html_edition_in_a_translation(self):
        result = self.html(self.root / "index-ru.html", "--language", "ru")
        self.assertEqual(result.returncode, 0, result.stderr)
        html = (self.root / "index-ru.html").read_text(encoding="utf-8")
        self.assertIn("Последний билет", html)
        self.assertIn("Ветер и билет.", html)
        self.assertEqual(html.count("data:image/"), 2)
        primary = self.html(self.root / "index-en.html", "--language", "en")
        self.assertEqual(primary.returncode, 0, primary.stderr)
        self.assertIn("The Last Ticket", (self.root / "index-en.html").read_text())

    def test_unknown_language_writes_nothing(self):
        result = self.html(self.root / "index-de.html", "--language", "de")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "index-de.html").exists())
        result = self.build(self.root / "editions/v03", "--language", "ru")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "editions").exists())


if __name__ == "__main__":
    unittest.main()
