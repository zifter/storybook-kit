"""Regression cases for the story pipeline: brief, rules report, translation check, approval."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/storybook-kit/skills"
CHECK = SKILLS / "story-write/scripts/story_check.py"
APPROVAL = SKILLS / "story-approve/scripts/approval.py"
AUDIT = SKILLS / "story-review/scripts/audit_project.py"
RETRO = SKILLS / "story-retro/scripts/retro.py"
FIXTURE = ROOT / "tests/fixtures/story"
RETRO_FIXTURE = ROOT / "tests/fixtures/retro"

sys.path.insert(0, str(SKILLS / "story-write/scripts"))
import story_text  # noqa: E402


def run(script, *args, cwd=None):
    return subprocess.run(
        [sys.executable, "-B", str(script), *map(str, args)],
        capture_output=True,
        text=True,
        check=False,
        cwd=cwd,
    )


class StoryFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        shutil.copytree(FIXTURE, self.root / "fixture")
        self.book = self.root / "fixture/library/glim-trail"

    def check(self, *args, ok=True):
        done = run(CHECK, *args, cwd=self.root)
        self.assertEqual(done.returncode, 0 if ok else 1, done.stdout + done.stderr)
        return json.loads(done.stdout)

    def project(self):
        return json.loads((self.book / "project.json").read_text(encoding="utf-8"))

    def save(self, project):
        (self.book / "project.json").write_text(json.dumps(project, ensure_ascii=False), encoding="utf-8")


class BriefTests(StoryFixture):
    def test_confirmed_brief(self):
        data = self.check("brief", self.book)
        self.assertTrue(data["brief"].endswith("brief/v02.md"))
        self.assertEqual(data["reader_age"], 6)
        self.assertEqual(data["languages"], ["en", "ru"])
        self.assertEqual(data["read_aloud_minutes"], [2, 3])
        self.assertEqual(data["targets"]["en"]["words"], [260, 390])
        self.assertEqual(data["targets"]["en"]["limit"], [208, 468])
        self.assertEqual(data["targets"]["ru"]["words"], [210, 315])
        self.assertEqual(data["likeness"], {"from_photos": False, "people": [], "photos": None, "consent": None,
                                            "backends": None})
        self.assertEqual(data["warnings"], [])
        self.assertEqual(data["applies"], ["always", "bedtime", "franchise", "journey", "real-place"])
        self.assertEqual([n["name"] for n in data["names"]], ["Lev", "Glim", "Dad"])
        self.assertEqual(data["names"][1]["ru"], "Глим")

    def test_draft_brief_with_unknowns_fails(self):
        data = self.check("brief", self.book / "brief/v01.md", ok=False)
        self.assertIn("field not answered: Genre", data["problems"])
        self.assertIn("field not answered: Plot type", data["problems"])
        self.assertIn("field not answered: Style reference", data["problems"])
        self.assertTrue(any("Status is not 'confirmed'" in p for p in data["problems"]))
        self.assertIn("3 open question(s) left", data["problems"])
        self.assertIn("field not answered: Likeness", data["problems"])
        self.assertTrue(any(p.startswith("Cast: 'maybe' is not an answer") for p in data["problems"]))

    def test_missing_field_and_bad_language(self):
        text = (self.book / "brief/v02.md").read_text(encoding="utf-8")
        text = text.replace("- **Tone:** brave, warm, a little funny\n", "")
        text = text.replace("**Languages:** en, ru", "**Languages:** English, ru")
        (self.book / "brief/v03.md").write_text(text, encoding="utf-8")
        data = self.check("brief", self.book / "brief/v03.md", ok=False)
        self.assertIn("missing field: Tone", data["problems"])
        self.assertTrue(any("'English' is not a BCP 47 tag" in p for p in data["problems"]))

    def test_documented_example_brief_passes(self):
        text = (SKILLS / "story-brief/references/brief.md").read_text(encoding="utf-8")
        example = text.split("```markdown\n", 1)[1].split("```", 1)[0]
        data = story_text.parse_brief(example)
        self.assertTrue(data["ok"], data["problems"])
        self.assertTrue(data["likeness"]["from_photos"])
        self.assertEqual(data["paces"], {"en": 120})

    def test_target(self):
        data = self.check("target", "--minutes", "5-7", "--language", "en", "ru", "xx")
        self.assertEqual(data["en"]["words"], [650, 910])
        self.assertEqual(data["ru"]["words"], [525, 735])
        self.assertEqual(data["xx"]["wpm"], story_text.DEFAULT_WPM)
        data = self.check("--wpm", "120", "target", "--minutes", "4", "--language", "en")
        self.assertEqual(data["en"]["words"], [480, 480])


class TextTests(unittest.TestCase):
    def test_headings_links_and_comments_are_not_read_aloud(self):
        text = (
            "# Title words here\n\n## S01 | Start | A girl and a kite\n\n"
            "[Mia](../characters/mia.md) runs. <!-- note to self -->\nShe laughs!\n\n"
            "## S02 | Up | The kite flies\n\n— Look, — says Mia.\n"
        )
        data = story_text.stats(text, "en", 6)
        self.assertEqual(data["words"], 7)
        self.assertEqual([s["id"] for s in data["scenes"]], ["S01", "S02"])
        self.assertEqual(data["scenes"][0]["image"], "A girl and a kite")
        self.assertEqual(data["sentences"], 3)
        self.assertEqual(data["dialogue_paragraphs"], 1)

    def test_sentence_limits_by_age(self):
        self.assertEqual(story_text.sentence_limits(3), {"average": 8, "maximum": 12})
        self.assertEqual(story_text.sentence_limits(6), {"average": 12, "maximum": 20})
        self.assertEqual(story_text.sentence_limits(12), {"average": 18, "maximum": 35})
        long = "word " * 31 + "end."
        self.assertFalse(story_text.sentences_ok(story_text.stats(long, "en", 6)))

    def test_name_forms(self):
        self.assertTrue(story_text.name_form("Lev's", "Lev", "en"))
        self.assertFalse(story_text.name_form("Leva", "Lev", "en"))
        for form in ("Глима", "Глиму", "Глимом"):
            self.assertTrue(story_text.name_form(form, "Глим", "ru"), form)
        for form in ("Лёву", "Лёвы", "Лёвой"):
            self.assertTrue(story_text.name_form(form, "Лёва", "ru"), form)
        self.assertFalse(story_text.name_form("Милла", "Мила", "ru"))
        scenes = [{"id": "S01", "paragraphs": ["Мила и Милла."]}]
        report = story_text.name_report(scenes, ["Мила"], "ru")
        self.assertEqual(report["variants"], [{"scene": "S01", "found": "Милла", "expected": "Мила"}])

    def test_names_field(self):
        self.assertEqual(
            story_text.parse_names("Lev (ru: Лёва, uk: Льова); Dad"),
            [{"name": "Lev", "ru": "Лёва", "uk": "Льова"}, {"name": "Dad"}],
        )
        self.assertEqual(story_text.parse_names("none"), [])

    def test_rules_reference_lists_every_rule(self):
        rules = story_text.load_rules()
        ids = [rule["id"] for rule in rules]
        self.assertEqual(ids, [f"R{n:02d}" for n in range(1, len(ids) + 1)])
        self.assertEqual(len({rule["key"] for rule in rules}), len(rules))
        for rule in rules:
            self.assertIn(rule["check"], ("auto", "judged"))
            self.assertIn(rule["severity"], ("must", "should"))
            self.assertIn(rule["applies"], ("always", "journey", "bedtime", "real-place", "franchise",
                                            "retelling", "outline"))
        text = (SKILLS / "story-write/references/story-rules.md").read_text(encoding="utf-8")
        for rule in rules:
            self.assertRegex(text, rf"\| {rule['id']} \| `{rule['key']}` \| {rule['check']} \| "
                                   rf"{rule['severity']} \| {rule['applies']} \|")


class ReportTests(StoryFixture):
    def test_approved_draft_passes_every_rule(self):
        data = self.check("report", self.book)
        self.assertTrue(data["ok"])
        self.assertEqual(data["manuscript"], "manuscript/v02.md")
        self.assertEqual(data["score"], {"passed": 25, "applicable": 25, "must_failed": [], "should_failed": [],
                                         "overridden": [], "advisory_failed": []})
        self.assertEqual(data["stats"]["words"], 300)
        self.assertEqual(data["stats"]["minutes"], 2.3)
        self.assertEqual(data["stats"]["target_words"], [260, 390])
        self.assertEqual(data["review_problems"], [])
        self.assertEqual(len(data["text_sha256"]), 64)
        self.assertEqual(data["stats"]["refrains"], ["step by step stone by stone"])
        status = {rule["id"]: rule["status"] for rule in data["rules"]}
        self.assertEqual(status["R17"], "n/a")
        self.assertEqual(data["review"], "checks/manuscript-v02.review.json")

    def test_first_draft_fails_seed_lessons(self):
        data = self.check("report", self.book, "--manuscript", "manuscript/v01.md", ok=False)
        self.assertIn("no review file checks/manuscript-v01.review.json",
                      {rule["id"]: rule for rule in data["rules"]}["R01"]["note"])
        data = self.check("report", self.book, "--manuscript", "manuscript/v01.md",
                          "--review", "checks/manuscript-v02.review.json", ok=False)
        status = {rule["id"]: rule for rule in data["rules"]}
        for rule in ("R02", "R03", "R19", "R21"):
            self.assertEqual(status[rule]["status"], "fail", rule)
        self.assertIn("Leva (expected Lev)", status["R21"]["note"])
        self.assertIn("missing: S01", status["R19"]["note"])
        # The review file is for v02, so the judged rules are not scored for v01.
        self.assertEqual(status["R01"]["status"], "unscored")
        self.assertIn("review is for manuscript/v02.md", status["R01"]["note"])

    def test_missing_verdicts_block_approval(self):
        (self.book / "checks/manuscript-v02.review.json").unlink()
        data = self.check("report", self.book, ok=False)
        self.assertIn("R01", data["score"]["must_failed"])
        self.assertIn("R14", data["score"]["must_failed"])
        self.assertNotIn("R02", data["score"]["must_failed"])

    def test_failed_verdict(self):
        review = json.loads((self.book / "checks/manuscript-v02.review.json").read_text(encoding="utf-8"))
        review["verdicts"]["R07"] = {"pass": False, "note": "Dad reads the sign"}
        (self.book / "checks/review.json").write_text(json.dumps(review), encoding="utf-8")
        data = self.check("report", self.book, "--review", "checks/review.json", ok=False)
        self.assertEqual(data["score"]["must_failed"], ["R07"])

    def test_write_once(self):
        data = self.check("report", self.book, "--write")
        self.assertEqual(data["written"], ["checks/manuscript-v02.json", "checks/manuscript-v02.md"])
        markdown = (self.book / "checks/manuscript-v02.md").read_text(encoding="utf-8")
        self.assertIn("Score: 25/25 rules passed", markdown)
        self.assertIn("Read-aloud: about 2.3 min", markdown)
        # Same text, a changed verdict: the report is replaced.
        review = self.book / "checks/manuscript-v02.review.json"
        data = json.loads(review.read_text(encoding="utf-8"))
        data["verdicts"]["R09"] = {"pass": False, "note": "S02 is flat"}
        review.write_text(json.dumps(data), encoding="utf-8")
        again = self.check("report", self.book, "--write")
        self.assertTrue(again["replaced"])
        self.assertIn("should failed: R09", (self.book / "checks/manuscript-v02.md").read_text(encoding="utf-8"))
        # A changed text: refused.
        path = self.book / "manuscript/v02.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nOne more line.\n", encoding="utf-8")
        again = run(CHECK, "report", self.book, "--write")
        self.assertEqual(again.returncode, 1)
        self.assertIn("never overwritten", again.stderr)

    def test_outline(self):
        data = self.check("outline", self.book)
        self.assertEqual(data["total_words"], 295)
        self.assertIsNone(data["cover"])
        self.assertIn("no Cover row: plan the cover as its own row", data["warnings"])
        self.assertEqual([row["scene"] for row in data["rows"]], ["S01", "S02", "S03", "S04", "S05", "S06"])
        path = self.book / "plan/outline-v01.md"
        path.write_text(path.read_text(encoding="utf-8").replace("| 55 |", "| 255 |"), encoding="utf-8")
        data = self.check("outline", self.book, ok=False)
        self.assertIn("budget 495 words is outside the target 260-390 by more than 20% (208-468)", data["problems"])
        path.write_text(path.read_text(encoding="utf-8").replace("| 255 |", "| 155 |")
                        .replace("| --- |\n", "| --- |\n| Cover | 0 | Title page | Lev on the path | 0 |\n", 1),
                        encoding="utf-8")
        data = self.check("outline", self.book)
        self.assertEqual(data["total_words"], 395)
        self.assertIn("over by 5 words", data["warnings"][0])
        self.assertEqual(data["cover"]["visible_action"], "Lev on the path")
        path.write_text(path.read_text(encoding="utf-8").replace("| S02 |", "| two |"), encoding="utf-8")
        data = self.check("outline", self.book, ok=False)
        self.assertIn("row 3 (scene 'two'): scene must be an ID such as S01, or 'Cover'", data["problems"])

    def test_errors(self):
        done = run(CHECK, "report", self.root / "missing")
        self.assertEqual(done.returncode, 1)
        self.assertIn("project.json", done.stderr)
        done = run(CHECK, "report", self.book, "--manuscript", "../outside.md")
        self.assertEqual(done.returncode, 1)
        self.assertIn("inside", done.stderr)


class TranslationTests(StoryFixture):
    def test_translation_is_consistent(self):
        data = self.check("translation", self.book, "--language", "ru")
        self.assertTrue(data["ok"], data["problems"])
        self.assertEqual(data["words"], 232)
        self.assertEqual(data["target_words"], [210, 315])
        self.assertEqual(data["names"][2], {"name": "Dad", "form": "папа", "primary_scenes": ["S01", "S03"],
                                            "scenes": ["S01", "S03"]})
        written = self.check("translation", self.book, "--language", "ru", "--write")["written"]
        self.assertEqual(written, ["checks/manuscript-v02.ru.json", "checks/manuscript-v02.ru.md"])

    def test_broken_translation(self):
        path = self.book / "manuscript/v02.ru.md"
        text = path.read_text(encoding="utf-8")
        text = text.replace("хвостик Глима гаснет", "хвостик Глимма гаснет")
        text = text.replace("Глиму жарко, он устал.", "Ему жарко.")
        text = text.split("## S06")[0]
        path.write_text(text, encoding="utf-8")
        data = self.check("translation", self.book, "--language", "ru", ok=False)
        problems = "\n".join(data["problems"])
        self.assertIn("differ from the primary scenes", problems)
        self.assertIn("S04: Глимма looks like Глим", problems)
        self.assertIn("Glim -> Глим", problems)

    def test_unknown_language(self):
        done = run(CHECK, "translation", self.book, "--language", "de")
        self.assertEqual(done.returncode, 1)
        self.assertIn("no translation with language 'de'", done.stderr)


class ApprovalTests(StoryFixture):
    def approval(self, *args, ok=True):
        done = run(APPROVAL, *args, cwd=self.root)
        self.assertEqual(done.returncode, 0 if ok else 1, done.stdout + done.stderr)
        return done.stdout

    def audit(self, *args):
        done = run(AUDIT, self.book, *args)
        return done.returncode, json.loads(done.stdout) if done.stdout.startswith("{") else done.stdout

    def test_record_and_check(self):
        out = json.loads(self.approval("check", self.book, ok=False))
        self.assertEqual([t["status"] for t in out["texts"]], ["missing", "missing"])
        self.check("report", self.book, "--write")
        recorded = json.loads(self.approval("record", self.book, "--by", "owner", "--date", "2026-12-20"))
        approval = recorded["manuscript_approval"]
        self.assertEqual(approval["manuscript"], "manuscript/v02.md")
        self.assertEqual(approval["check"], "checks/manuscript-v02.json")
        self.assertTrue(approval["check_ok"])
        self.assertEqual(recorded["warnings"], [])
        self.assertEqual(self.project()["manuscript_approval"]["approved_on"], "2026-12-20")
        self.approval("check", self.book, "--primary")
        out = self.approval("check", self.book, "--quiet", ok=False)
        self.assertEqual(out.splitlines(), ["en manuscript/v02.md: approved", "ru manuscript/v02.ru.md: missing"])
        recorded = json.loads(self.approval("record", self.book, "--by", "owner", "--language", "ru"))
        self.assertIn("no check report", recorded["warnings"][0])
        self.approval("check", self.book)

    def test_changed_text_makes_approval_stale(self):
        self.approval("record", self.book, "--by", "owner")
        path = self.book / "manuscript/v02.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nOne more line.\n", encoding="utf-8")
        out = self.approval("check", self.book, "--primary", "--quiet", ok=False)
        self.assertIn("stale (manuscript/v02.md changed after it was approved)", out)
        project = self.project()
        project["artifacts"]["manuscript"] = "manuscript/v01.md"
        self.save(project)
        out = self.approval("check", self.book, "--primary", "--quiet", ok=False)
        self.assertIn("approved manuscript/v02.md, but the words of the current manuscript "
                      "manuscript/v01.md differ", out)

    def test_links_and_wrapping_keep_the_approval(self):
        self.approval("record", self.book, "--by", "owner")
        text = (self.book / "manuscript/v02.md").read_text(encoding="utf-8")
        text = text.replace("Lev fills his bottle.", "[Lev](../characters/lev/start.md)\nfills his bottle.")
        text = text.replace("Dad ties his boots.", "Dad ties his boots. <!-- check boots -->")
        (self.book / "manuscript/v03.md").write_text(text, encoding="utf-8")
        project = self.project()
        project["artifacts"]["manuscript"] = "manuscript/v03.md"
        self.save(project)
        out = self.approval("check", self.book, "--primary", "--quiet")
        self.assertEqual(out.strip(), "en manuscript/v03.md: approved")

    def test_record_errors(self):
        done = run(APPROVAL, "record", self.book, "--by", "owner", "--language", "de")
        self.assertEqual(done.returncode, 1)
        self.assertIn("no text with language 'de'", done.stderr)
        done = run(APPROVAL, "record", self.book, "--by", "owner", "--date", "20 Dec")
        self.assertEqual(done.returncode, 1)

    def test_audit_reports_approval(self):
        code, report = self.audit()
        self.assertEqual(code, 0, report)
        self.assertEqual(report["approval"]["status"], "missing")
        self.assertEqual(report["approval"]["problems"], [])
        self.assertEqual(report["approval"]["warnings"], [])
        receipt = self.book / "renders/s01/attempts/v01.json"
        receipt.parent.mkdir(parents=True)
        receipt.write_text('{"status": "succeeded"}', encoding="utf-8")
        code, report = self.audit()
        self.assertEqual(code, 0)
        self.assertIn("render receipts exist", report["approval"]["warnings"][0])
        code, out = self.audit("--require-approval", "--quiet")
        self.assertEqual(code, 1)
        self.assertIn("approval: en: manuscript manuscript/v02.md is not approved", out)
        self.assertIn("approval: ru: manuscript manuscript/v02.ru.md is not approved", out)
        self.approval("record", self.book, "--by", "owner")
        self.approval("record", self.book, "--by", "owner", "--language", "ru")
        code, report = self.audit("--require-approval")
        self.assertEqual(code, 1, "an approval without a passing check does not pass publication")
        self.check("report", self.book, "--write")
        self.check("translation", self.book, "--language", "ru", "--write")
        code, report = self.audit("--require-approval")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["approval"]["status"], "approved")
        path = self.book / "manuscript/v02.ru.md"
        path.write_text(path.read_text(encoding="utf-8").replace("Лёва", "Лёвушка", 1), encoding="utf-8")
        code, report = self.audit()
        self.assertEqual(code, 1)
        self.assertEqual(report["approval"]["status"], "stale")
        self.assertEqual(report["approval"]["problems"],
                         ["ru: manuscript/v02.ru.md changed after it was approved"])

    def test_malformed_approval(self):
        project = self.project()
        project["manuscript_approval"] = {"manuscript": "manuscript/v02.md"}
        self.save(project)
        code, report = self.audit()
        self.assertEqual(code, 1)
        self.assertEqual(report["approval"]["status"], "invalid")


class RetroApprovalSignalTests(unittest.TestCase):
    def test_renders_before_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            shutil.copytree(RETRO_FIXTURE, root / "fixture")
            book = root / "fixture/library/trail-hike"
            done = run(RETRO, "timeline", book, "--no-audit")
            self.assertEqual(done.returncode, 0, done.stderr)
            signals = {s["kind"]: s for s in json.loads(done.stdout)["signals"]}
            self.assertEqual(signals["renders_before_approval"]["count"], 7)
            self.assertIn("no manuscript_approval", signals["renders_before_approval"]["note"])
            project = json.loads((book / "project.json").read_text(encoding="utf-8"))
            project["manuscript_approval"] = {"manuscript": "manuscript/v03.md", "text_sha256": "0" * 64,
                                              "approved_by": "owner", "approved_on": "2000-01-01"}
            (book / "project.json").write_text(json.dumps(project), encoding="utf-8")
            done = run(RETRO, "timeline", book, "--no-audit")
            kinds = {s["kind"] for s in json.loads(done.stdout)["signals"]}
            self.assertNotIn("renders_before_approval", kinds)


if __name__ == "__main__":
    unittest.main()
