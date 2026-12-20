"""Checks for how hosts install the Kit and how consumers pin and run it."""

import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/storybook-kit"
SKILLS = PLUGIN / "skills"
EXPECTED_SKILLS = {
    "story-approve",
    "story-artbook",
    "story-brief",
    "story-imagegen",
    "story-plan",
    "story-references",
    "story-render",
    "story-research",
    "story-retro",
    "story-review",
    "story-studio",
    "story-translate",
    "story-workflow",
    "story-write",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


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


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.codex = read_json(PLUGIN / "plugin.json")
        self.claude = read_json(PLUGIN / ".claude-plugin/plugin.json")

    def test_one_version_across_manifests_and_changelog(self):
        version = self.codex["version"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertEqual(self.claude["version"], version)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        released = re.findall(r"^## \[(\d+\.\d+\.\d+)\]", changelog, re.MULTILINE)
        self.assertTrue(released, "CHANGELOG.md has no released entry")
        self.assertEqual(released[0], version, "newest CHANGELOG entry must be the manifest version")

    def test_manifests_describe_the_same_plugin(self):
        for key in ("name", "repository", "license"):
            self.assertEqual(self.claude[key], self.codex[key], key)
        self.assertEqual(self.claude["author"]["name"], self.codex["author"]["name"])

    def test_mit_license(self):
        text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("MIT License"))
        self.assertRegex(text, r"Copyright \(c\) \d{4} zifter")
        self.assertEqual(self.codex["license"], "MIT")
        self.assertEqual(self.claude["license"], "MIT")

    def test_codex_marketplace_points_at_the_plugin(self):
        market = read_json(ROOT / ".agents/plugins/marketplace.json")
        self.assertEqual(market["name"], "storybook-kit")
        [entry] = market["plugins"]
        self.assertEqual(entry["name"], self.codex["name"])
        self.assertEqual(entry["source"], {"source": "local", "path": "./plugins/storybook-kit"})

    def test_claude_marketplace_points_at_the_plugin(self):
        market = read_json(ROOT / ".claude-plugin/marketplace.json")
        self.assertEqual(market["name"], "storybook-kit")
        self.assertTrue(market["owner"]["name"])
        [entry] = market["plugins"]
        self.assertEqual(entry["name"], self.claude["name"])
        self.assertEqual(entry["source"], "./plugins/storybook-kit")
        self.assertTrue((ROOT / entry["source"] / ".claude-plugin/plugin.json").is_file())
        self.assertNotIn("version", entry, "the version lives in the plugin manifest only")

    def test_skills_are_discoverable(self):
        found = {path.parent.name for path in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(found, EXPECTED_SKILLS)
        for name in found:
            text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            front = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
            self.assertIsNotNone(front, name)
            self.assertIn(f"name: {name}\n", front.group(1) + "\n")
            self.assertRegex(front.group(1), r"(?m)^description: \S")


class StudioPackagingTests(unittest.TestCase):
    STUDIO = PLUGIN / "studio"

    def metadata(self):
        import tomllib

        text = (self.STUDIO / "studio.py").read_text(encoding="utf-8")
        block = re.search(r"(?ms)^# /// script\n(.*?)^# ///$", text)
        self.assertIsNotNone(block, "studio.py needs PEP 723 inline metadata")
        return tomllib.loads(
            "".join(line[2:] if line.startswith("# ") else line[1:] for line in
                    block.group(1).splitlines(keepends=True))
        )

    def test_dependencies_are_pinned_and_locked(self):
        meta = self.metadata()
        self.assertEqual(meta["requires-python"], ">=3.11")
        self.assertTrue(meta["dependencies"])
        for requirement in meta["dependencies"]:
            self.assertRegex(requirement, r"^[A-Za-z0-9_.-]+==[0-9][0-9A-Za-z.]*$")
        lock = (self.STUDIO / "studio.py.lock").read_text(encoding="utf-8")
        for requirement in meta["dependencies"]:
            name, version = requirement.split("==")
            self.assertIn(f'name = "{name}"\nversion = "{version}"', lock)

    def test_studio_tests_run_in_ci(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("uv export --script plugins/storybook-kit/studio/studio.py", workflow)
        self.assertIn("-s tests/studio", workflow)


class SkillPathTests(unittest.TestCase):
    def test_commands_name_scripts_relative_to_the_skill_dir(self):
        bare = re.compile(r"python3 (?!<skill-dir>/)\S*scripts/")
        for path in PLUGIN.rglob("*.md"):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                self.assertIsNone(
                    bare.search(line),
                    f"{path.relative_to(ROOT)}:{number} runs a script without <skill-dir>/",
                )

    def test_skills_that_run_scripts_explain_skill_dir(self):
        for path in SKILLS.glob("*/SKILL.md"):
            text = path.read_text(encoding="utf-8")
            if "<skill-dir>" in text:
                self.assertIn("folder that holds this SKILL.md", text, path.parent.name)

    def test_every_entry_point_stops_clearly_below_python_3_11(self):
        """Each script with a __main__ checks the version before any other import and
        parses on Python 3.8 syntax, so an old python3 prints a message, not a traceback."""
        import ast  # noqa: PLC0415

        entry_points = [p for p in [*SKILLS.glob("*/scripts/*.py"), PLUGIN / "studio/studio.py"]
                        if "__main__" in p.read_text(encoding="utf-8")]
        self.assertGreaterEqual(len(entry_points), 14)
        for path in entry_points:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, feature_version=(3, 8))
            body = [node for node in tree.body
                    if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))]
            self.assertIsInstance(body[0], ast.Import, path.name)
            self.assertEqual([alias.name for alias in body[0].names], ["sys"], path.name)
            guard = body[1]
            self.assertIsInstance(guard, ast.If, path.name)
            self.assertIn("sys.version_info < (3, 11)", ast.unparse(guard.test), path.name)
        for module in [*SKILLS.glob("*/scripts/*.py")]:
            ast.parse(module.read_text(encoding="utf-8"), feature_version=(3, 8))

    def test_old_python_gets_a_message(self):
        old = shutil.which("python3.9") or shutil.which("python3.10")
        if old is None:
            for candidate in ("/usr/bin/python3",):
                done = subprocess.run([candidate, "-c", "import sys; print(sys.version_info < (3, 11))"],
                                      capture_output=True, text=True, check=False) if Path(candidate).exists() else None
                if done and done.stdout.strip() == "True":
                    old = candidate
        if old is None:
            self.skipTest("no Python older than 3.11 here; CI runs this on 3.9")
        script = SKILLS / "story-review/scripts/audit_project.py"
        done = subprocess.run([old, "-B", str(script), "--help"], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 1)
        self.assertIn("audit_project.py: Storybook Kit needs Python 3.11 or newer", done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_story_rules_reference_and_data_agree_exactly(self):
        """Drift: the Markdown table and story-rules.json list the same rules, in order,
        with the same fields and titles, and every rule ID the docs mention exists."""
        rules = json.loads((SKILLS / "story-write/references/story-rules.json").read_text(encoding="utf-8"))["rules"]
        text = (SKILLS / "story-write/references/story-rules.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (R\d\d) \| `([^`]+)` \| (\w+) \| (\w+) \| ([\w-]+) \| (.+?) \|$", text, re.MULTILINE)
        self.assertEqual(rows, [(r["id"], r["key"], r["check"], r["severity"], r["applies"], r["title"]) for r in rules])
        self.assertEqual(len({r["id"] for r in rules}), len(rules))
        self.assertEqual(len({r["key"] for r in rules}), len(rules))
        ids = {r["id"] for r in rules}
        for path in [*PLUGIN.rglob("*.md"), ROOT / "README.md"]:
            for mentioned in re.findall(r"\bR(\d\d)\b", path.read_text(encoding="utf-8")):
                self.assertIn(f"R{mentioned}", ids, f"{path.relative_to(ROOT)} mentions R{mentioned}")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"against {len(rules)} [story rules]", readme)

    def test_documented_paces_and_age_bands_match_the_code(self):
        sys.path.insert(0, str(SKILLS / "story-write/scripts"))
        import story_text  # noqa: PLC0415

        text = (SKILLS / "story-write/references/story-rules.md").read_text(encoding="utf-8")
        documented = {}
        for languages, wpm in re.findall(r"^\| ((?:`[a-z]+`(?:, )?)+) \| (\d+) \|$", text, re.MULTILINE):
            for language in re.findall(r"`([a-z]+)`", languages):
                documented[language] = int(wpm)
        self.assertEqual(documented, story_text.READ_ALOUD_WPM)
        self.assertIn(f"| other | {story_text.DEFAULT_WPM} |", text)
        bands = [tuple(map(int, row)) for row in
                 re.findall(r"^\| (\d+) \| (\d+) \| (\d+) \|$", text, re.MULTILINE)]
        self.assertEqual(bands, list(story_text.SENTENCE_LIMITS))

    def test_brief_format_lists_the_fields_the_check_reads(self):
        sys.path.insert(0, str(SKILLS / "story-write/scripts"))
        import story_text  # noqa: PLC0415

        text = (SKILLS / "story-brief/references/brief.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (`?[A-Z][\w -]+`?) \| (yes|no) \|", text, re.MULTILINE)
        required = [name.strip("`") for name, needed in rows if needed == "yes" and name.strip("`") != "Status"]
        optional = [name for name, needed in rows if needed == "no"]
        self.assertEqual(required, list(story_text.BRIEF_FIELDS))
        self.assertEqual(sorted(optional), sorted(story_text.BRIEF_OPTIONAL))

    def test_readme_lists_every_skill(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        listed = set(re.findall(r"\(plugins/storybook-kit/skills/(story-[a-z-]+)/SKILL\.md\)", readme))
        self.assertEqual(listed, EXPECTED_SKILLS)

    def test_examples_use_invented_places(self):
        """The Kit's examples once put a real trail in the wrong place; they are invented now."""
        for root in (PLUGIN, ROOT / "tests/fixtures"):
            for path in root.rglob("*"):
                if path.is_file() and path.suffix in (".md", ".json"):
                    text = path.read_text(encoding="utf-8")
                    for word in ("Akamas", "Aphrodite", "Афродит"):
                        self.assertNotIn(word, text, f"{path.relative_to(ROOT)} names {word}")

    def test_scripts_run_from_an_installed_copy_in_another_workspace(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary = Path(temporary).resolve()
            installed = temporary / "cache/storybook-kit/0.0.0"
            shutil.copytree(PLUGIN, installed, ignore=shutil.ignore_patterns("__pycache__"))
            workspace = temporary / "other-app"
            book = workspace / "content/books/test"
            files = {
                "project.json": json.dumps(
                    {
                        "schema_version": 1,
                        "id": "test",
                        "title": "Book",
                        "artifacts": {
                            "manuscript": "manuscript.md",
                            "render_inventory": "inventory.json",
                        },
                    }
                ),
                "manuscript.md": "# Book\n\n## S01 | Start | A lantern\n\nA lantern glows.\n",
                "inventory.json": json.dumps(
                    {
                        "schema_version": 1,
                        "assets": [
                            {"id": "s01", "kind": "scene", "selected": {"image": "assets/s01.png"}}
                        ],
                    }
                ),
            }
            for name, content in files.items():
                (book / name).parent.mkdir(parents=True, exist_ok=True)
                (book / name).write_text(content, encoding="utf-8")
            (book / "assets").mkdir()
            (book / "assets/s01.png").write_bytes(png(4, 3))

            def run(script, *args):
                return subprocess.run(
                    [sys.executable, "-B", str(installed / "skills" / script), *args],
                    cwd=workspace,
                    capture_output=True,
                    text=True,
                    check=False,
                )

            audit = run("story-review/scripts/audit_project.py", "content/books/test")
            self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
            build = run(
                "story-review/scripts/build_edition.py",
                "content/books/test",
                "--external-assets",
                "--output",
                "content/books/test/editions/v01",
            )
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            edition = read_json(book / "editions/v01/edition.json")
            self.assertEqual([scene["id"] for scene in edition["scenes"]], ["S01"])
            self.assertEqual(edition["scenes"][0]["image"], "images/S01.png")
            self.assertFalse((ROOT / "content").exists())


if __name__ == "__main__":
    unittest.main()
