"""Regression cases for the book retrospective (story-retro)."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins/storybook-kit/skills/story-retro"
SCRIPT = SKILL / "scripts/retro.py"
FIXTURE = ROOT / "tests/fixtures/retro"
EXAMPLE = SKILL / "references/example/2026-12-20.json"


def run(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *map(str, args)],
        capture_output=True,
        text=True,
        check=False,
        cwd=cwd,
    )


def tree_digest(folder):
    return {
        path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


class RetroTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        shutil.copytree(FIXTURE, self.root / "fixture")
        self.library = self.root / "fixture/library"
        self.book = self.library / "trail-hike"
        self.notes = self.root / "fixture/owner-notes.md"

    def timeline(self, *extra):
        done = run("timeline", self.book, "--notes", self.notes, *extra, cwd=self.root)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_timeline_catches_the_seed_lessons(self):
        data = self.timeline()
        signals = {(s["stage"], s["kind"]): s for s in data["signals"]}
        # 1. lullaby instead of an adventure: the brief and the manuscript were redone.
        self.assertEqual(signals[("intake", "brief_revisions")]["count"], 1)
        self.assertEqual(signals[("story", "manuscript_revisions")]["count"], 2)
        # 2. pine forest instead of the real trail: references were redone.
        self.assertEqual(signals[("references", "references_revisions")]["count"], 1)
        # 3. pencil picked without asking, replaced by the owner's reference.
        style = signals[("style", "style_changed")]
        self.assertIn("pencil -> owner-gouache", style["note"])
        self.assertEqual(signals[("imagegen", "scene_regenerations")]["count"], 4)
        self.assertEqual(signals[("imagegen", "scene_failed_calls")]["count"], 1)
        # 4. text feedback after images had been made: no text approval gate.
        self.assertEqual(signals[("story", "text_feedback_after_renders")]["count"], 2)
        # 5. a separate book instead of a translation.
        split = signals[("translation", "split_translation")]
        self.assertEqual(split["evidence"], ["../trail-hike-ru/project.json"])
        self.assertEqual(data["siblings"][0]["shared_scenes"], ["S01", "S02", "S03"])

    def test_timeline_details(self):
        data = self.timeline()
        self.assertEqual(data["book"], "trail-hike")
        self.assertEqual(data["notes"][0]["lines"], 10)
        self.assertEqual(
            data["versions"]["manuscript"][""],
            ["manuscript/v01.md", "manuscript/v02.md", "manuscript/v03.md"],
        )
        s01 = next(job for job in data["renders"] if job["id"] == "s01")
        self.assertEqual(s01["attempts"], 3)
        self.assertEqual(s01["rejected"], 2)
        self.assertEqual(s01["selected_attempt"], "renders/s01/attempts/v03.json")
        self.assertEqual(s01["styles"], ["owner-gouache@v01", "pencil@v01"])
        stages = {c["text"][:20]: c["stage"] for c in data["comments"]}
        self.assertEqual(stages["Mia looks older than"], "characters")
        self.assertEqual(stages["Nobody asked me abou"], "style")
        self.assertEqual(stages["Pencil again? I sent"], "imagegen")
        self.assertEqual([e["at"] for e in data["events"]], sorted(e["at"] for e in data["events"]))
        self.assertEqual(data["audit"], {"ran": True, "passed": True, "problems": []})
        self.assertEqual(self.timeline("--no-audit")["audit"], {"ran": False})

    def test_timeline_is_read_only_and_never_overwrites(self):
        before = tree_digest(self.library)
        self.timeline()
        self.assertEqual(tree_digest(self.library), before)
        out = self.book / "retro/2026-12-20.timeline.json"
        first = run("timeline", self.book, "--output", out)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, "")
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["book"], "trail-hike")
        again = run("timeline", self.book, "--output", out)
        self.assertNotEqual(again.returncode, 0)
        self.assertIn("never overwritten", again.stderr)

    def test_translations_entry_is_not_a_split(self):
        project = json.loads((self.book / "project.json").read_text(encoding="utf-8"))
        project["translations"] = [
            {"language": "ru", "title": "По тропе Чаячьей скалы", "manuscript": "manuscript/v03.ru.md"}
        ]
        (self.book / "project.json").write_text(json.dumps(project), encoding="utf-8")
        shutil.rmtree(self.library / "trail-hike-ru")
        data = run("timeline", self.book, "--no-audit")
        kinds = {s["kind"] for s in json.loads(data.stdout)["signals"]}
        self.assertNotIn("split_translation", kinds)

    def test_missing_book_or_notes(self):
        done = run("timeline", self.root / "nothing")
        self.assertEqual(done.returncode, 1)
        self.assertIn("project.json", done.stderr)
        done = run("timeline", self.book, "--notes", self.root / "missing.md")
        self.assertEqual(done.returncode, 1)

    def test_worked_example_is_valid_and_covers_the_fixture(self):
        done = run("check", EXAMPLE)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(done.stdout.strip(), "retro summary valid")
        example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(
            [f["stage"] for f in example["findings"]],
            ["intake", "references", "style", "story", "translation"],
        )
        for finding in example["findings"]:
            for path in finding["evidence"]:
                self.assertTrue((self.book / path.split("#")[0]).is_file(), path)
        for proposal in example["proposals"]:
            self.assertTrue((ROOT / proposal["file"]).is_file(), proposal["file"])
        self.assertTrue((SKILL / "references/example" / "2026-12-20.md").is_file())

    def test_check_verifies_evidence_and_proposal_files(self):
        example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        retro = self.book / "retro"
        retro.mkdir()
        (retro / "2026-12-20.json").write_text(json.dumps(example), encoding="utf-8")
        done = run("check", retro / "2026-12-20.json")
        self.assertEqual(done.returncode, 0, done.stdout)
        example["findings"][0]["evidence"].append("references/NOPE.md")
        example["findings"][1]["evidence"].append("manuscript/v99.md#x")
        example["proposals"][0]["file"] = "plugins/storybook-kit/skills/story-workflow/missing.md"
        (retro / "2026-12-21.json").write_text(json.dumps(example), encoding="utf-8")
        done = run("check", retro / "2026-12-21.json")
        self.assertEqual(done.returncode, 1)
        self.assertIn("F1: evidence references/NOPE.md does not exist in trail-hike", done.stdout)
        self.assertIn("F2: evidence manuscript/v99.md#x does not exist in trail-hike", done.stdout)
        self.assertIn("P1: plugins/storybook-kit/skills/story-workflow/missing.md does not exist in the Kit", done.stdout)
        example["proposals"][0]["new_file"] = True
        path = self.root / "elsewhere.json"
        path.write_text(json.dumps(example), encoding="utf-8")
        done = run("check", path, "--book", self.book)
        self.assertNotIn("P1:", done.stdout)
        self.assertIn("F1: evidence references/NOPE.md", done.stdout)
        done = run("check", path)
        self.assertNotIn("F1: evidence references/NOPE.md", done.stdout)
        self.assertIn("evidence paths were not checked", done.stderr)

    def test_related_books_and_version_events(self):
        other = self.library / "gull-rock-lullaby"
        (other / "brief").mkdir(parents=True)
        (other / "project.json").write_text(json.dumps(
            {"schema_version": 1, "id": "gull-rock-lullaby", "title": "A Lullaby for Gull Rock", "language": "en"}),
            encoding="utf-8")
        data = self.timeline("--no-audit")
        self.assertEqual([b["id"] for b in data["related_books"]], ["gull-rock-lullaby"])
        self.assertEqual(data["related_books"][0]["shared"]["title"], ["gull", "rock"])
        signals = {s["kind"]: s for s in data["signals"]}
        self.assertEqual(signals["related_book"]["stage"], "intake")
        self.assertEqual(signals["related_book"]["evidence"], ["../gull-rock-lullaby/project.json"])
        kinds = {e["kind"] for e in data["events"]}
        self.assertIn("version:manuscript", kinds)
        self.assertIn("version:brief", kinds)
        self.assertNotIn("trail-hike-ru", [b["path"] for b in data["related_books"]])

    def test_audit_that_cannot_run_is_not_a_book_problem(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        import retro  # noqa: PLC0415

        original = retro.AUDIT
        retro.AUDIT = self.root / "broken_audit.py"
        retro.AUDIT.write_text("raise AttributeError(\"module 'hashlib' has no attribute 'file_digest'\")\n",
                               encoding="utf-8")
        try:
            audit = retro.run_audit(self.book)
        finally:
            retro.AUDIT = original
        self.assertFalse(audit["ran"])
        self.assertIn("the audit did not run: AttributeError", audit["error"])
        signals = retro.collect_signals({}, [], [], [], [], audit, [])
        self.assertNotIn("audit_problems", {s["kind"] for s in signals})

    def test_check_reports_problems(self):
        example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        example["findings"][0]["evidence"] = []
        example["findings"][1]["stage"] = "vibes"
        example["findings"][2]["cost"]["regenerations"] = -1
        example["proposals"][0]["file"] = "plugins/storybook-kit/skills/story-write/SKILL.md"
        example["proposals"][1]["findings"] = ["F9"]
        path = self.root / "bad.json"
        path.write_text(json.dumps(example), encoding="utf-8")
        done = run("check", path)
        self.assertEqual(done.returncode, 1)
        self.assertTrue(done.stdout.startswith("retro summary invalid: 6 problems"), done.stdout)
        for text in (
            "F1: evidence needs at least one path",
            "F2: stage must be one of",
            "F3: cost.regenerations must be a count",
            "P1: file must be a path inside skills/story-workflow/",
            "P2: unknown finding F9",
            "F2: P2 does not name it back in its findings",
        ):
            self.assertIn(text, done.stdout)

    def test_aggregate_across_books(self):
        retro = self.book / "retro"
        retro.mkdir()
        shutil.copy(EXAMPLE, retro / "2026-12-20.json")
        other = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        other["book"] = "trail-hike-ru"
        other["findings"] = other["findings"][4:]
        other["findings"][0]["evidence"] = ["project.json"]
        other["proposals"] = other["proposals"][4:]
        (self.library / "trail-hike-ru/retro").mkdir()
        (self.library / "trail-hike-ru/retro/2026-12-21.json").write_text(json.dumps(other), encoding="utf-8")
        (retro / "2026-12-22.json").write_text("{}", encoding="utf-8")
        done = run("aggregate", self.library)
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(len(data["retros"]), 2)
        self.assertEqual(data["invalid"][0]["path"], "trail-hike/retro/2026-12-22.json")
        self.assertEqual(data["by_stage"]["style"], {"findings": 1, "rewrites": 0, "regenerations": 3})
        self.assertEqual(data["by_stage"]["translation"]["findings"], 2)
        self.assertEqual(
            data["by_skill"]["story-workflow"],
            {"proposals": 4, "books": ["trail-hike", "trail-hike-ru"]},
        )


if __name__ == "__main__":
    unittest.main()
