"""Regression cases for the world register, prompt composition and image generation."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins/storybook-kit/skills"


def png(color=(200, 100, 50)):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    raw = b"".join(b"\x00" + bytes(color) * 4 for _ in range(4))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


MANUSCRIPT = """# Pigs

## S01 | Summer | Three pigs in a meadow

Three pigs played in the meadow.

## S02 | Straw | A straw hut

Pip built a straw hut.

## S03 | Wind | The hut blows away

The wolf blew the hut away.

## S04 | Night | By the fire

At night Pip sat by the fire.
"""


class WorldAndGenerationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.book()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, (dict, list)):
            content = json.dumps(content, ensure_ascii=False)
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

    def world(self, **overrides):
        world = {
            "schema_version": 1,
            "source_manuscript": "manuscript.md",
            "subjects": [
                {
                    "id": "straw-hut",
                    "kind": "place",
                    "name": "the straw hut",
                    "prompt": "a round hut of golden straw",
                    "initial": "absent",
                    "anchors": [
                        {
                            "paragraph": 2,
                            "start": 10,
                            "exact": "a straw hut",
                            "state": "built",
                        }
                    ],
                    "states": [
                        {"id": "absent", "exists": False},
                        {"id": "built", "description": "intact"},
                        {
                            "id": "ruined",
                            "prompt": "only a flat heap of scattered straw",
                        },
                    ],
                }
            ],
            "scenes": {
                "S01": {"time": "day"},
                "S02": {
                    "time": "midday",
                    "visible": [{"subject": "straw-hut", "state": "built"}],
                    "changes": [
                        {"subject": "straw-hut", "from": "absent", "to": "built"}
                    ],
                },
                "S03": {
                    "time": "evening",
                    "changes": [
                        {"subject": "straw-hut", "from": "built", "to": "ruined"}
                    ],
                },
                "S04": {"time": "night", "light": "firelight"},
            },
        }
        world.update(overrides)
        self.write("world/index.json", world)
        return world

    def book(self):
        self.write(
            "project.json",
            {
                "schema_version": 1,
                "id": "pigs",
                "title": "Pigs",
                "artifacts": {
                    "manuscript": "manuscript.md",
                    "characters": "characters/index.json",
                    "world": "world/index.json",
                    "artbook_board": "artbook/board-v01.json",
                },
            },
        )
        self.write("manuscript.md", MANUSCRIPT)
        visible = {
            "S01": ["pip", "wolf"],
            "S02": ["pip"],
            "S03": ["wolf"],
            "S04": ["pip"],
        }
        self.write(
            "characters/index.json",
            {
                "schema_version": 1,
                "manuscript": "manuscript.md",
                "source_manuscript": "manuscript.md",
                "characters": [
                    {
                        "id": "pip",
                        "name": "Pip",
                        "description": "Розовый поросёнок.",
                        "prompt": "a small pink piglet in a yellow shirt",
                        "states": [{"id": "default", "reference_item": "pip"}],
                    },
                    {
                        "id": "wolf",
                        "name": "Wolf",
                        "prompt": "a lanky grey wolf",
                        "states": [{"id": "default", "reference_item": "wolf"}],
                    },
                ],
                "scenes": {
                    scene: {
                        "visible": [{"character": c, "state": "default"} for c in cast],
                        "interactions": [],
                    }
                    for scene, cast in visible.items()
                },
            },
        )
        self.world()
        self.write("artbook/style.txt", "Ink and watercolor.")
        for shade, name in enumerate(("study", "pip", "wolf")):
            self.write(f"artbook/{name}.png", png((shade * 60, 100, 50)))
        self.write(
            "artbook/board-v01.json",
            {
                "schema_version": 1,
                "version": "v01",
                "selected_style": "ink",
                "items": [
                    {
                        "id": "ink",
                        "kind": "style",
                        "revision": "v01",
                        "title": "Ink",
                        "image": "artbook/study.png",
                        "prompt": "artbook/style.txt",
                    },
                    {
                        "id": "pip",
                        "kind": "character",
                        "title": "Pip",
                        "image": "artbook/pip.png",
                    },
                    {
                        "id": "wolf",
                        "kind": "character",
                        "title": "Wolf",
                        "image": "artbook/wolf.png",
                    },
                ],
            },
        )
        for scene in ("S01", "S02", "S03", "S04"):
            self.write(
                f"scenes/{scene}/spec-v01.md",
                f"# {scene}\n\n## Render brief\n\nScene {scene} action.\n\n"
                "## Must show\n\n- the action\n\n## Must not show\n\n- a second sun\n",
            )

    def audit(self):
        result = self.cli("story-review", "audit_project.py")
        return result, json.loads(result.stdout) if result.stdout else None

    def test_audit_checks_world_continuity_and_time(self):
        result, report = self.audit()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(report["world"]["status"], "checked")

        world = self.world()
        world["scenes"]["S03"]["changes"][0]["from"] = "absent"
        del world["scenes"]["S04"]["time"]
        self.write("world/index.json", world)
        result, report = self.audit()
        self.assertNotEqual(result.returncode, 0)
        problems = "\n".join(report["world"]["problems"])
        self.assertIn("S03: straw-hut changes from absent but was built", problems)
        self.assertIn("S04: time of day is not recorded", problems)

    def test_compose_turns_world_state_into_constraints(self):
        result = self.cli("story-render", "compose_prompt.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads((self.root / "renders/plan.json").read_text())
        jobs = {job["id"]: job for job in plan["jobs"]}
        self.assertEqual(list(jobs), ["s01", "s02", "s03", "s04"])

        s01 = (self.root / jobs["s01"]["prompt"]).read_text()
        self.assertIn(
            "The straw hut (a round hut of golden straw) must not appear anywhere", s01
        )
        self.assertIn("a lanky grey wolf", s01)
        self.assertIn("Ink and watercolor.", s01)
        self.assertEqual(
            [entry["id"] for entry in jobs["s01"]["inputs"]],
            ["ink@v01", "pip/default", "wolf/default"],
        )

        s02 = (self.root / jobs["s02"]["prompt"]).read_text()
        self.assertIn("- the straw hut: a round hut of golden straw.", s02)
        self.assertNotIn("intact", s02)
        self.assertIn("PLACES AND PROPS IN THE FRAME\n- the straw hut", s02)
        self.assertNotIn(
            "Wolf", s02.split("CHARACTERS IN THE FRAME")[1].split("PLACES")[0]
        )

        s04 = (self.root / jobs["s04"]["prompt"]).read_text()
        self.assertIn("night; firelight", s04)
        self.assertIn(
            "If the straw hut appears anywhere, it looks like this: only a flat heap",
            s04,
        )
        checks = json.loads((self.root / jobs["s04"]["checks"]).read_text())
        self.assertIn("a second sun", checks["must_not_show"])
        self.assertTrue(checks["continuity"])

        again = self.cli("story-render", "compose_prompt.py", "S04")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(
            sorted(p.name for p in (self.root / "scenes/S04/attempts").iterdir()),
            ["v01"],
        )

    def test_generate_records_receipts_and_reuses_results(self):
        self.assertEqual(
            self.cli("story-render", "compose_prompt.py", "S01", "S02").returncode, 0
        )
        self.write(
            "renders/s01/attempts/v00.json",
            {
                "schema_version": 1,
                "status": "succeeded",
                "note": "legacy, no fingerprint",
            },
        )
        fake = self.write(
            "tools/fake.py",
            "import sys, pathlib, shutil\n"
            "out = pathlib.Path(sys.argv[2])\n"
            "assert pathlib.Path(sys.argv[1]).read_text().startswith('Make one')\n"
            "assert len(sys.argv[3:]) >= 2\n"
            f"out.write_bytes(pathlib.Path({str(self.root / 'artbook/pip.png')!r}).read_bytes())\n",
        )
        command = f"{sys.executable} {fake} {{prompt}} {{output}} {{inputs}}"
        run = self.cli(
            "story-imagegen",
            "generate.py",
            "--backend",
            "command",
            "--command",
            command,
            "--limit",
            "1",
        )
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        report = json.loads(run.stdout)
        self.assertEqual([r["status"] for r in report["results"]], ["succeeded"])
        self.assertEqual(report["over_limit"], ["s02"])
        receipt = json.loads((self.root / report["results"][0]["receipt"]).read_text())
        self.assertEqual(receipt["style_used"], {"id": "ink", "revision": "v01"})
        self.assertTrue((self.root / receipt["result"]["path"]).is_file())

        run = self.cli(
            "story-imagegen",
            "generate.py",
            "--backend",
            "command",
            "--command",
            command,
            "--limit",
            "5",
        )
        report = json.loads(run.stdout)
        self.assertEqual([r["id"] for r in report["results"]], ["s02"])
        self.assertIn({"id": "s01", "status": "reuse"}, report["skipped"])

        failing = f"{sys.executable} -c 'import sys; sys.exit(3)' {{output}}"
        self.write("scenes/S01/spec-v02.md", "## Render brief\n\nA new framing.\n")
        self.assertEqual(
            self.cli("story-render", "compose_prompt.py", "S01").returncode, 0
        )
        run = self.cli(
            "story-imagegen",
            "generate.py",
            "--backend",
            "command",
            "--command",
            failing,
            "--limit",
            "1",
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout)["results"][0]["status"], "failed")
        plan = self.cli("story-render", "plan_renders.py")
        statuses = {job["id"]: job["status"] for job in json.loads(plan.stdout)["jobs"]}
        self.assertEqual(statuses["s01"], "retry_needed")

    def test_record_attempt_stores_an_external_image(self):
        self.assertEqual(
            self.cli("story-render", "compose_prompt.py", "S02").returncode, 0
        )
        show = self.cli("story-imagegen", "record_attempt.py", "s02", "--show")
        self.assertEqual(show.returncode, 0, show.stderr)
        self.assertEqual(
            [i["role"] for i in json.loads(show.stdout)["inputs_in_order"]],
            ["style", "character"],
        )
        image = self.write("download.png", png((10, 20, 30)))
        done = self.cli(
            "story-imagegen",
            "record_attempt.py",
            "s02",
            "--image",
            str(image),
            "--backend",
            "mcp",
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        plan = self.cli("story-render", "plan_renders.py")
        self.assertEqual(json.loads(plan.stdout)["jobs"][0]["status"], "reuse")

    @unittest.skipUnless(
        subprocess.run(
            [sys.executable, "-c", "import PIL"], capture_output=True, check=False
        ).returncode
        == 0,
        "Pillow is not installed",
    )
    def test_contact_sheet_tiles_candidates_in_reading_order(self):
        self.assertEqual(
            self.cli("story-render", "compose_prompt.py", "S01", "S03").returncode, 0
        )
        for job in ("s01", "s03"):
            image = self.write(f"{job}.png", png())
            self.cli("story-imagegen", "record_attempt.py", job, "--image", str(image))
        out = self.root / "sheet.jpg"
        result = self.cli(
            "story-review", "contact_sheet.py", "--candidates", "--output", str(out)
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["sheets"][0]["scenes"], ["S01", "S03"])
        self.assertEqual(report["missing"], ["S02", "S04"])
        self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()
