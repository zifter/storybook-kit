"""Regression cases for the Storybook Kit command-line workflow."""

import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins/storybook-kit/skills"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_edition import jpeg, png, webp  # noqa: E402  real image bytes


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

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

    def cli(self, skill, script, *args):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(SKILLS / skill / "scripts" / script),
                str(self.root),
                *args,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def project(self, **artifacts):
        self.write(
            "project.json",
            {
                "schema_version": 1,
                "id": "test",
                "title": "Book",
                "artifacts": artifacts,
            },
        )

    def test_build_uses_active_manuscript_and_selected_image_without_overwriting_export(
        self,
    ):
        self.project(
            manuscript="draft/v02.md",
            render_inventory="inventory.json",
            preview="index.html",
        )
        heading = "# Story\n\n## S01 | First scene | A bright river\n\n"
        self.write("draft/v01.md", heading + "Old text.")
        self.write(
            "draft/v02.md",
            heading + "[A](../characters/a/default.md) takes a new route.",
        )
        self.write("characters/a/default.md", "# A")
        image = jpeg(30, 20)
        self.write("assets/chosen.jpg", image)
        self.write("scenes/S01.jpg", b"old wrong choice")
        self.write(
            "inventory.json",
            {
                "schema_version": 1,
                "assets": [
                    {
                        "id": "s01",
                        "kind": "scene",
                        "selected": {"image": "assets/chosen.jpg"},
                    }
                ],
            },
        )
        old = self.write("index.html", "Previously published")
        output = self.root / "index-v02.html"
        result = self.cli("story-review", "build_edition.py", "--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        html = output.read_text()
        self.assertIn("A takes a new route.", html)
        self.assertNotIn("characters/", html)
        self.assertIn('data-scene="S01"', html)
        self.assertIn(base64.b64encode(image).decode(), html)
        self.assertEqual(old.read_text(), "Previously published")
        refusal = self.cli("story-review", "build_edition.py", "--output", str(old))
        self.assertNotEqual(refusal.returncode, 0)
        self.assertEqual(old.read_text(), "Previously published")

    def catalog(self, **fields):
        project = {
            "schema_version": 1,
            "id": "test",
            "title": "Book",
            "artifacts": {},
        }
        project.update(fields)
        self.write("project.json", project)
        return self.cli("story-review", "audit_project.py")

    def test_book_without_catalog_fields_stays_valid(self):
        result = self.catalog()
        self.assertEqual(result.returncode, 0, result.stderr)
        catalog = json.loads(result.stdout)["catalog"]
        self.assertEqual(catalog["status"], "missing")
        self.assertEqual(catalog["problems"], [])

    def test_documented_example_manifest_passes_catalog_audit(self):
        text = (SKILLS / "story-workflow/references/project.md").read_text()
        example = next(
            json.loads(block)
            for block in re.findall(r"```json\n(.*?)```", text, re.DOTALL)
            if '"genre"' in block
        )
        self.write("project.json", example)
        self.write(example["artifacts"]["cover"], jpeg(600, 900))
        self.write(example["artifacts"]["manuscript"], "# Story")
        result = self.cli("story-review", "audit_project.py", "--require-catalog")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["catalog"]["status"], "checked")

    def test_documented_translation_example_passes_the_audit(self):
        text = (SKILLS / "story-workflow/references/project.md").read_text()
        example = next(
            json.loads(block)
            for block in re.findall(r"```json\n(.*?)```", text, re.DOTALL)
            if '"translations"' in block
        )
        example["artifacts"].pop("characters")
        example["translations"][0].pop("characters")
        self.write("project.json", example)
        self.write(example["artifacts"]["manuscript"], "# Ticket\n\n## S01 | Rain | Rain\n\nText.")
        self.write(example["translations"][0]["manuscript"], "# Билет\n\n## S01 | Дождь | Дождь\n\nТекст.")
        for pointer in (example["artifacts"]["edition"], example["translations"][0]["edition"]):
            html = "index.html" if pointer.endswith("edition.json") else "index.ru.html"
            self.write(pointer, {"html": html, "scenes": [{"id": "S01", "image": None}]})
            self.write(str(Path(pointer).parent / html), "<p>edition</p>")
        result = self.cli("story-review", "audit_project.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["translations"]["status"], "checked")

    def test_valid_catalog_values(self):
        for age in ("3+", "0+", "6-9", "12-18"):
            for language in ("ru", "en-GB", "sr-Latn-RS", "es-419", "de-CH-1996"):
                with self.subTest(age=age, language=language):
                    result = self.catalog(
                        genre="fairy-tale",
                        age=age,
                        language=language,
                        summary="Кондуктор теряет билет. Он ищет его всю ночь!",
                    )
                    self.assertEqual(result.returncode, 0, result.stdout)
                    self.assertEqual(
                        json.loads(result.stdout)["catalog"]["status"], "checked"
                    )

    def test_malformed_catalog_values_fail_the_audit(self):
        cases = {
            "genre": ["fairytale", "Fairy-tale", ["fairy-tale"]],
            "age": ["6", "9-6", "6\u20139", "21+", "06+", 6, "6-6", "3-19"],
            "language": ["russian", "en_GB", "EN-gb", "en-gb", "", "ru-"],
            "summary": [
                "",
                "   ",
                "One. Two. Three. Four.",
                "One. Two. Three. Four without a stop",
                "Line one.\nLine two.",
                "x" * 401,
                None,
            ],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    result = self.catalog(**{field: value})
                    self.assertEqual(result.returncode, 1, result.stderr)
                    catalog = json.loads(result.stdout)["catalog"]
                    self.assertEqual(catalog["status"], "invalid")
                    self.assertEqual(len(catalog["problems"]), 1, catalog)

    def test_summary_sentence_count_handles_closing_quotes(self):
        result = self.catalog(summary="«Где билет?» Он ищет. «Вот он!»")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_cover_must_be_an_existing_raster_inside_the_book(self):
        self.write("cover.html", "<p>cover</p>")
        for cover in ("cover.html", "missing.jpg", "../outside.jpg", 3):
            with self.subTest(cover=cover):
                result = self.catalog(artifacts={"cover": cover})
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(
                    "cover", json.loads(result.stdout)["catalog"]["problems"][0]
                )
        # A cover with an image suffix must also be a readable image of that size.
        for name, content in (("art/cover.WEBP", b"RIFF"), ("cover.png", b"plain text, not a picture")):
            with self.subTest(cover=name):
                self.write(name, content)
                result = self.catalog(artifacts={"cover": name})
                self.assertEqual(result.returncode, 1, result.stdout)
        self.write("art/cover.WEBP", webp(b"VP8X", 600, 900))
        result = self.catalog(artifacts={"cover": "art/cover.WEBP"})
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_require_catalog_reports_missing_fields_only_when_requested(self):
        self.write("cover.png", png(60, 90))
        fields = {
            "genre": "animals",
            "age": "4-6",
            "language": "en",
            "artifacts": {"cover": "cover.png"},
        }
        result = self.catalog(**fields)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(json.loads(result.stdout)["catalog"]["status"], "partial")
        result = self.cli("story-review", "audit_project.py", "--require-catalog")
        self.assertEqual(result.returncode, 1)
        catalog = json.loads(result.stdout)["catalog"]
        self.assertEqual(catalog["missing"], ["summary"])
        self.assertEqual(catalog["problems"], ["missing catalog field: summary"])
        self.catalog(summary="A fox finds a home.", **fields)
        result = self.cli("story-review", "audit_project.py", "--require-catalog")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_genre_documentation_matches_vocabulary(self):
        references = SKILLS / "story-workflow/references"
        vocabulary = json.loads((references / "genres.json").read_text())
        ids = [genre["id"] for genre in vocabulary["genres"]]
        self.assertEqual(len(ids), len(set(ids)))
        for genre in ids:
            self.assertRegex(genre, r"^[a-z]+(-[a-z]+)*$")
        section = (references / "catalog.md").read_text().split("## Genre vocabulary")[1]
        documented = re.findall(r"^\| `([a-z-]+)` \|", section, re.MULTILINE)
        self.assertEqual(documented, ids)

    def graph_fixture(self):
        self.project(manuscript="story.md", characters="cast.json")
        self.write("story.md", "# Story\n\n## S01\n\nA helps B.\n\n## S02\n\nA waits.")
        return {
            "schema_version": 1,
            "manuscript": "story.md",
            "source_manuscript": "story.md",
            "characters": [
                {"id": name, "states": [{"id": "default"}]} for name in ("a", "b")
            ],
            "scenes": {
                "S01": {
                    "interactions": [
                        {
                            "from": {"character": "a", "state": "default"},
                            "to": {"character": "b", "state": "default"},
                            "kind": "helps",
                            "evidence": {
                                "paragraph": 1,
                                "start": 0,
                                "exact": "A helps B.",
                            },
                        }
                    ]
                },
                "S02": {"interactions": []},
            },
        }

    def test_strict_reference_audit_catches_a_broken_cast(self):
        graph = self.graph_fixture()
        self.write("cast.json", graph)
        self.write("story.md", "# Story\n\n## S01\n\nA helps B.\n\n## S02\n\n[A](characters/a/gone.md) waits.")
        quiet = self.cli("story-review", "audit_project.py", "--require-references", "--quiet")
        self.assertEqual(quiet.returncode, 1)
        self.assertIn("references: manuscript links a missing character card at line 9: characters/a/gone.md",
                      quiet.stdout)
        self.assertIn("references: S02: no visible or mentioned character and no 'reason' in the register",
                      quiet.stdout)
        # Without the strict flag the default audit result for existing books is unchanged.
        self.assertEqual(self.cli("story-review", "audit_project.py", "--quiet").returncode, 0)

    def test_audit_marks_missing_and_fabricated_scenes(self):
        graph = self.graph_fixture()
        self.write("cast.json", graph)
        result = self.cli("story-review", "audit_project.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["graph"]["status"], "checked")
        graph["scenes"]["S99"] = graph["scenes"].pop("S02")
        self.write("cast.json", graph)
        result = self.cli("story-review", "audit_project.py")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)["graph"]
        self.assertIn("Missing scene in character register: S02", report["problems"])
        self.assertIn("Unexpected scene in character register: S99", report["problems"])
        graph["scenes"] = {}
        self.write("cast.json", graph)
        result = self.cli("story-review", "audit_project.py")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(json.loads(result.stdout)["graph"]["problems"]), 2)

    def test_audit_rejects_self_edges_and_evidence_from_another_scene(self):
        graph = self.graph_fixture()
        edge = graph["scenes"]["S01"]["interactions"].pop()
        edge["to"] = edge["from"]
        graph["scenes"]["S02"]["interactions"].append(edge)
        self.write("cast.json", graph)
        result = self.cli("story-review", "audit_project.py")
        self.assertEqual(result.returncode, 1)
        problems = json.loads(result.stdout)["graph"]["problems"]
        self.assertTrue(any("distinct characters" in issue for issue in problems))
        self.assertTrue(
            any("invalid interaction evidence" in issue for issue in problems)
        )

    def translated(self, **changes):
        """A book with an English story.md and a Russian translation; returns the audit."""
        graph = self.graph_fixture()
        self.write("cast.json", graph)
        self.write("story.ru.md", "# Сказка\n\n## S01\n\nА помогает Б.\n\n## S02\n\nА ждёт.")
        russian = json.loads(json.dumps(graph))
        russian["manuscript"] = russian["source_manuscript"] = "story.ru.md"
        russian["scenes"]["S01"]["interactions"][0]["evidence"]["exact"] = "А помогает Б."
        self.write("cast.ru.json", russian)
        entry = {
            "language": "ru",
            "title": "Сказка",
            "summary": "А помогает Б.",
            "translator": "В.",
            "manuscript": "story.ru.md",
            "characters": "cast.ru.json",
        }
        entry.update(changes)
        entry = {key: value for key, value in entry.items() if value is not None}
        project = json.loads((self.root / "project.json").read_text())
        project.update(language="en", translations=[entry])
        self.write("project.json", project)
        return russian

    def audit_translations(self, *flags):
        result = self.cli("story-review", "audit_project.py", *flags)
        return result.returncode, json.loads(result.stdout)["translations"]

    def test_translation_with_matching_scenes_and_anchors_is_checked(self):
        self.translated()
        code, report = self.audit_translations()
        self.assertEqual(code, 0, report)
        self.assertEqual(report["status"], "checked")
        self.assertEqual(
            report["languages"], [{"language": "ru", "scenes": 2, "graph": "checked"}]
        )

    def test_single_language_book_has_no_translations_section_problems(self):
        self.write("cast.json", self.graph_fixture())
        code, report = self.audit_translations("--require-catalog")
        self.assertEqual(report, {"status": "none", "languages": [], "problems": []})

    def test_translation_language_must_be_valid_and_distinct(self):
        for language, message in [
            ("RU", "canonical case"),
            ("en", "same language as the primary"),
            (None, "BCP 47"),
        ]:
            with self.subTest(language=language):
                self.translated(language=language)
                code, report = self.audit_translations()
                self.assertEqual(code, 1)
                self.assertTrue(any(message in p for p in report["problems"]), report)
        self.translated()
        project = json.loads((self.root / "project.json").read_text())
        project["translations"].append(dict(project["translations"][0]))
        self.write("project.json", project)
        code, report = self.audit_translations()
        self.assertEqual(code, 1)
        self.assertIn("translation ru: language is repeated", report["problems"])

    def test_translation_scenes_must_match_the_primary(self):
        self.translated()
        self.write("story.ru.md", "# Сказка\n\n## S02\n\nА ждёт.\n\n## S01\n\nА помогает Б.")
        code, report = self.audit_translations()
        self.assertEqual(code, 1)
        self.assertTrue(
            any("scenes S02 S01 differ from the primary scenes S01 S02" in p for p in report["problems"]),
            report,
        )

    def test_stale_anchor_in_translation_register(self):
        russian = self.translated()
        russian["scenes"]["S01"]["interactions"][0]["evidence"]["exact"] = "A helps B."
        self.write("cast.ru.json", russian)
        code, report = self.audit_translations()
        self.assertEqual(code, 1)
        self.assertTrue(
            any(p.startswith("translation ru: S01: missing relation or invalid") for p in report["problems"]),
            report,
        )

    def test_translation_summary_required_only_under_catalog_gate(self):
        self.translated(summary=None)
        code, report = self.audit_translations()
        self.assertEqual(code, 0, report)
        code, report = self.audit_translations("--require-catalog")
        self.assertEqual(code, 1)
        self.assertIn("translation ru: missing catalog field: summary", report["problems"])
        self.translated(summary="Раз.\nДва.", title=" ", edition="missing/edition.ru.json")
        code, report = self.audit_translations()
        self.assertEqual(code, 1)
        for problem in (
            "translation ru: summary must be one nonempty paragraph",
            "translation ru: title is missing",
            "translation ru: edition 'missing/edition.ru.json' does not exist",
        ):
            self.assertIn(problem, report["problems"])

    def test_audit_preserves_legacy_projects_and_rejects_unsupported_versions(self):
        self.project()
        self.write("one.jpg", b"same")
        self.write("two.jpg", b"same")
        self.write("index.html", '<img src="data:image/jpeg;base64,c2FtZQ==">')
        result = self.cli("story-review", "audit_project.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["graph"]["status"], "missing_register")
        self.assertEqual(report["images"]["extra_bytes"], 4)
        self.assertEqual(report["images"]["embedded_image_instances"], 1)
        self.write("project.json", {"schema_version": 99, "artifacts": {}})
        result = self.cli("story-review", "audit_project.py")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unsupported project schema", result.stderr)

    def test_render_plan_reuses_only_verified_identical_attempts(self):
        for name in ("one", "two"):
            self.write(f"{name}.prompt", f"Draw scene {name}")
            self.write(f"{name}.jpg", f"{name} reference".encode())
        self.write(
            "renders/plan.json",
            {
                "schema_version": 1,
                "jobs": [
                    {
                        "id": name,
                        "generator": "example",
                        "prompt": f"{name}.prompt",
                        "inputs": [
                            {"role": "character", "id": name, "path": f"{name}.jpg"}
                        ],
                    }
                    for name in ("one", "two")
                ],
            },
        )

        def jobs():
            result = self.cli("story-render", "plan_renders.py")
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)["jobs"]

        for job in jobs():
            name = job["id"]
            content = f"{name} output".encode()
            self.write(f"results/{name}.jpg", content)
            self.write(
                f"renders/{name}/attempts/v01.json",
                {
                    "schema_version": 1,
                    "fingerprint": job["fingerprint"],
                    "status": "succeeded",
                    "result": {
                        "path": f"results/{name}.jpg",
                        "sha256": hashlib.sha256(content).hexdigest(),
                    },
                },
            )
        self.assertEqual([job["status"] for job in jobs()], ["reuse", "reuse"])
        self.write("two.jpg", b"a revised appearance")
        one, two = jobs()
        self.assertEqual([one["status"], two["status"]], ["reuse", "ready"])
        self.write(
            "renders/two/attempts/v02.json",
            {
                "schema_version": 1,
                "fingerprint": two["fingerprint"],
                "status": "unknown",
            },
        )
        self.write("results/one.jpg", b"corrupted")
        self.assertEqual(
            [job["status"] for job in jobs()], ["retry_needed", "reconcile"]
        )
        # A call with an unknown outcome is never resubmitted, even with --retry.
        dry = self.cli("story-imagegen", "generate.py", "--backend", "command", "--command", "true",
                       "--limit", "5", "--retry", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        report = json.loads(dry.stdout)
        self.assertEqual(report["would_run"], ["one"])
        self.assertIn({"id": "two", "status": "reconcile"}, report["skipped"])
        done = self.cli("story-imagegen", "record_attempt.py", "two", "--reconciled", "no job in the provider log")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([job["status"] for job in jobs()], ["retry_needed", "retry_needed"])

    def test_require_references_reports_missing_visible_state(self):
        graph = self.graph_fixture()
        graph["scenes"]["S01"]["visible"] = [{"character": "a", "state": "default"}]
        self.write("cast.json", graph)
        result = self.cli("story-review", "audit_project.py", "--require-references")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            json.loads(result.stdout)["graph"]["visible_without_reference"],
            [{"scene": "S01", "character": "a", "state": "default"}],
        )
        quiet = self.cli(
            "story-review", "audit_project.py", "--require-references", "--quiet"
        )
        self.assertEqual(quiet.returncode, 1)
        lines = quiet.stdout.splitlines()
        self.assertEqual(lines[0], f"audit failed: {len(lines) - 1} problems")
        self.assertIn("references: S01: a/default is visible without an art-book reference", lines)
        # A strict reference audit also wants a world register and a cast or reason per scene.
        self.assertIn("references: no world register (artifacts.world): places, props and time of day "
                      "are not checked", lines)

    def test_quiet_audit_prints_summary_and_problems_with_the_same_exit_code(self):
        graph = self.graph_fixture()
        self.write("cast.json", graph)
        quiet = self.cli("story-review", "audit_project.py", "--quiet")
        self.assertEqual(quiet.returncode, 0, quiet.stderr)
        self.assertEqual(quiet.stdout, "audit passed: 0 problems\n")
        self.assertEqual(quiet.stderr, "")
        graph["scenes"]["S99"] = graph["scenes"].pop("S02")
        self.write("cast.json", graph)
        self.write("cover.gif", b"GIF89a")
        self.write(
            "project.json",
            {
                "schema_version": 1,
                "id": "test",
                "title": "Book",
                "genre": "animals",
                "artifacts": {
                    "manuscript": "story.md",
                    "characters": "cast.json",
                    "cover": "cover.gif",
                },
            },
        )
        full = self.cli("story-review", "audit_project.py", "--require-catalog")
        explicit = self.cli(
            "story-review", "audit_project.py", "--require-catalog", "--json"
        )
        for flag in ("--quiet", "-q"):
            quiet = self.cli("story-review", "audit_project.py", "--require-catalog", flag)
            self.assertEqual(quiet.returncode, full.returncode)
            self.assertEqual(quiet.returncode, 1)
            lines = quiet.stdout.splitlines()
            report = json.loads(full.stdout)
            expected = [
                f"{section}: {problem}"
                for section in ("graph", "catalog")
                for problem in report[section]["problems"]
            ]
            self.assertEqual(lines[0], f"audit failed: {len(expected)} problems")
            self.assertEqual(lines[1:], expected)
            self.assertIn("graph: Missing scene in character register: S02", lines)
            self.assertIn("catalog: missing catalog field: summary", lines)
        self.assertEqual(explicit.returncode, full.returncode)
        self.assertEqual(explicit.stdout, full.stdout)
        both = self.cli("story-review", "audit_project.py", "--json", "--quiet")
        self.assertEqual(both.returncode, 2)

    def test_store_reuses_identical_images_across_attempts(self):
        jpeg = b"\xff\xd8generated image bytes\xff\xd9"
        a = self.write("temporary-first.jpg", jpeg)
        b = self.write("temporary-second.jpeg", jpeg)
        first = self.cli("story-render", "store_image.py", str(a))
        second = self.cli("story-render", "store_image.py", str(b))
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        pointer = json.loads(first.stdout)
        self.assertEqual(pointer, json.loads(second.stdout))
        self.assertEqual((self.root / pointer["path"]).read_bytes(), jpeg)
        self.assertEqual(len(list((self.root / "assets/images").iterdir())), 1)
        a.write_bytes(jpeg[:-2])
        result = self.cli("story-render", "store_image.py", str(a))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(list((self.root / "assets/images").iterdir())), 1)

    def test_style_status_rejects_truncated_file_and_separates_legacy_receipts(self):
        self.project(artbook_board="board.json", render_inventory="inventory.json")
        self.write(
            "board.json",
            {
                "version": "v01",
                "selected_style": "blue",
                "items": [{"kind": "style", "id": "blue", "revision": "v01"}],
            },
        )
        self.write(
            "inventory.json",
            {
                "schema_version": 1,
                "assets": [
                    {
                        "id": "s01",
                        "kind": "scene",
                        "selected": {
                            "image": "frame.jpg",
                            "style_used": {"id": "blue", "revision": "v01"},
                        },
                    }
                ],
            },
        )
        path = self.write("frame.jpg", b"\xff\xd8truncated image")
        result = self.cli("story-render", "style_status.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout)["assets"][0]["status"], "damaged_image"
        )
        path.write_bytes(b"\xff\xd8some image bytes\xff\xd9")
        result = self.cli("story-render", "style_status.py")
        record = json.loads(result.stdout)["assets"][0]
        self.assertEqual(record["status"], "current")
        self.assertEqual(record["input_provenance"], "unknown")


if __name__ == "__main__":
    unittest.main()
