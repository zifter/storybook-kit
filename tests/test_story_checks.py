"""Regression cases for the v0.9.0 story-pipeline fixes found by dogfooding v0.8.0.

Brief parser and likeness, read-aloud length margin and owner overrides, the review
file, names (invented names, sentence-initial look-alikes), short refrains, the
setting check, the status command and the cast approval. All inputs are synthetic.
"""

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
FIXTURE = ROOT / "tests/fixtures/story"

sys.path.insert(0, str(SKILLS / "story-write/scripts"))
import story_text as st  # noqa: E402


def run(script, *args):
    return subprocess.run(
        [sys.executable, "-B", str(script), *map(str, args)], capture_output=True, text=True, check=False
    )


class Book(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        shutil.copytree(FIXTURE, self.root / "fixture")
        self.book = self.root / "fixture/library/glim-trail"

    def check(self, *args, ok=True):
        done = run(CHECK, *args)
        self.assertEqual(done.returncode, 0 if ok else 1, done.stdout + done.stderr)
        return json.loads(done.stdout)

    def edit(self, relative, old, new):
        path = self.book / relative
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def brief_with(self, old, new, ok=False):
        self.edit("brief/v02.md", old, new)
        return self.check("brief", self.book, ok=ok)

    def project(self):
        return json.loads((self.book / "project.json").read_text(encoding="utf-8"))

    def save(self, project):
        (self.book / "project.json").write_text(json.dumps(project, ensure_ascii=False), encoding="utf-8")

    def rules(self, data):
        return {rule["id"]: rule for rule in data["rules"]}


class BriefParserTests(Book):
    def setUp(self):
        super().setUp()
        # These cases test the keyword inference, which a Conditions field replaces.
        self.edit("brief/v02.md", "- **Conditions:** journey, bedtime, real-place, franchise\n", "")

    def test_confirmed_conditions_replace_the_inference(self):
        data = self.brief_with("- **Text:** new", "- **Text:** new\n- **Conditions:** journey", ok=True)
        self.assertEqual(data["applies"], ["always", "journey"])
        self.assertTrue(any("the confirmed Conditions are used" in w for w in data["warnings"]))
        self.edit("brief/v02.md", "**Conditions:** journey", "**Conditions:** quest")
        self.assertTrue(any(p.startswith("Conditions: unknown quest") for p in
                            self.check("brief", self.book, ok=False)["problems"]))

    def test_spanish_brief_warns_about_inference(self):
        data = self.check("brief", self.book)
        self.assertTrue(any(w.startswith("Conditions inferred from English and Russian keywords") for w in data["warnings"]))

    def test_numbered_questions_bare_minutes_and_duplicates(self):
        data = self.brief_with("## Open questions\n\n- none", "## Open questions\n\n1. Is Mum in it?")
        self.assertIn("1 open question(s) left", data["problems"])
        self.edit("brief/v02.md", "1. Is Mum in it?", "- none")
        data = self.brief_with("**Read-aloud time:** 2-3 minutes", "**Read-aloud time:** 2-3", ok=True)
        self.assertEqual(data["read_aloud_minutes"], [2, 3])
        data = self.brief_with("**Read-aloud time:** 2-3", "**Read-aloud time:** 0 minutes")
        self.assertIn("Read-aloud time: expected minutes, for example '5-7 minutes'", data["problems"])
        self.edit("brief/v02.md", "**Read-aloud time:** 0 minutes", "**Read-aloud time:** 2-3 minutes")
        data = self.brief_with("**Languages:** en, ru", "**Languages:** en, en")
        self.assertIn("Languages: a language is listed twice", data["problems"])

    def test_retelling_needs_a_source(self):
        data = self.brief_with("adventure hike with progress beats", "a retelling of a folk tale, a hike")
        self.assertTrue(any(p.startswith("Retelling source: a retelling needs") for p in data["problems"]))
    def test_russian_minutes_and_bedtime(self):
        data = self.brief_with("**Read-aloud time:** 2-3 minutes", "**Read-aloud time:** 5-10 минут", ok=True)
        self.assertEqual(data["read_aloud_minutes"], [5, 10])
        self.assertEqual(data["targets"]["ru"]["words"], [525, 1050])
        self.edit("brief/v02.md", "**Occasion:** bedtime read-aloud by a parent", "**Occasion:** чтение на ночь")
        self.edit("brief/v02.md", "calm landing for bedtime", "with a calm ending")
        self.assertIn("bedtime", self.check("brief", self.book)["applies"])

    def test_negated_lullaby_is_not_bedtime(self):
        self.edit("brief/v02.md", "**Occasion:** bedtime read-aloud by a parent", "**Occasion:** a gift")
        data = self.brief_with("adventure hike with progress beats, calm landing for bedtime",
                               "adventure hike, not a lullaby", ok=True)
        self.assertNotIn("bedtime", data["applies"])
        self.assertIn("journey", data["applies"])

    def test_none_with_a_comment(self):
        for value in ("none (an invented trail)", "None.", "нет, придуманная тропа"):
            self.edit("brief/v02.md", self.current("Real places"), value)
            self.assertNotIn("real-place", self.check("brief", self.book)["applies"], value)

    def current(self, field):
        text = (self.book / "brief/v02.md").read_text(encoding="utf-8")
        return st.parse_brief(text)["fields"][field]

    def test_youngest_reader(self):
        data = self.brief_with("**Reader:** Lev, 6", "**Reader:** Lev, 6, and Mia, 3", ok=True)
        self.assertEqual(data["reader_age"], 3)

    def test_open_answers_dates_and_style(self):
        data = self.brief_with("**Avoid:** getting lost for long, snakes, injuries", "**Avoid:** will ask later")
        self.assertIn("field not answered: Avoid", data["problems"])
        self.edit("brief/v02.md", "**Avoid:** will ask later", "**Avoid:** snakes")
        data = self.brief_with("Status: confirmed 2026-12-20", "Status: confirmed 20.12.2026")
        self.assertTrue(any("needs the date as YYYY-MM-DD" in p for p in data["problems"]))
        self.edit("brief/v02.md", "Status: confirmed 20.12.2026", "Status: confirmed 2026-12-20")
        data = self.brief_with(self.current("Style reference"), "agent's choice")
        self.assertTrue(any(p.startswith("Style reference: the agent never chooses") for p in data["problems"]))
        self.edit("brief/v02.md", "agent's choice", "agent's choice: the owner left the style to the agent")
        self.check("brief", self.book)

    def test_likeness_from_photos(self):
        likeness = self.current("Likeness")
        data = self.brief_with(likeness, "from photos: Lev, Dad")
        self.assertIn("Likeness: say where the private photos are kept ('; photos: <place outside the repository>')",
                      data["problems"])
        data = self.brief_with("from photos: Lev, Dad", "from photos: Lev, Dad; photos: references/family/")
        self.assertTrue(any("outside the book folder and the repository" in p for p in data["problems"]))
        data = self.brief_with("photos: references/family/", "photos: the owner's own photo folder, never committed")
        self.assertTrue(any(p.startswith("Likeness: record who may allow the photos") for p in data["problems"]))
        self.assertTrue(any(p.startswith("Likeness: record which image generators") for p in data["problems"]))
        data = self.brief_with("never committed", "never committed; consent: the parents agree; backends: codex-cli",
                               ok=True)
        self.assertEqual(data["likeness"]["people"], ["Lev", "Dad"])
        self.edit("brief/v02.md", "from photos: Lev, Dad;", "from photos: Lev, Dad, Grandma;")
        data = self.check("brief", self.book, ok=False)
        self.assertIn("Likeness: Grandma is not in the Cast", data["problems"])

    def test_new_fields_are_required(self):
        data = self.brief_with("- **Likeness:** " + self.current("Likeness") + "\n", "")
        self.assertIn("missing field: Likeness", data["problems"])

    def test_pace_and_franchise_warning(self):
        data = self.brief_with("**Retelling source:** none", "**Retelling source:** none\n"
                               "- **Read-aloud pace:** en 100, ru 80", ok=True)
        self.assertEqual(data["targets"]["en"]["words"], [200, 300])
        self.assertEqual(data["targets"]["ru"]["words"], [160, 240])
        data = self.brief_with(", and the owner agreed", "")
        self.assertTrue(any(p.startswith("Franchise requests: record that the owner was told") for p in data["problems"]))


class LengthTests(Book):
    def test_calibration_keeps_an_approved_bedtime_text(self):
        # About 1,070 Russian words approved by an owner for a 5-10 minute read: no must failure.
        target = {"wpm": st.wpm_for("ru"), "minutes": [5, 10], "words": st.target_words([5, 10], st.wpm_for("ru"))}
        target["limit"] = st.length_band(target["words"])
        sys.path.insert(0, str(CHECK.parent))
        import story_check  # noqa: PLC0415

        limit, exact, note = story_check.length_status(1074, target)
        self.assertEqual((limit, exact), ("pass", "fail"))
        self.assertIn("over by 24 words (about 0.2 min), within the 20% margin (420-1260)", note)
        self.assertEqual(story_check.length_status(1300, target)[0], "fail")
        self.assertEqual(story_check.length_status(800, target)[:2], ("pass", "pass"))

    def test_margin_and_override(self):
        self.edit("brief/v02.md", "**Read-aloud time:** 2-3 minutes", "**Read-aloud time:** 1.5-2 minutes")
        data = self.check("report", self.book)
        rules = self.rules(data)
        self.assertEqual(rules["R02"]["status"], "pass")
        self.assertEqual(rules["R25"]["status"], "fail")
        self.assertIn("over by 40 words", rules["R25"]["note"])
        self.assertEqual(data["score"]["should_failed"], ["R25"])
        review = self.book / "checks/manuscript-v02.review.json"
        reviewed = json.loads(review.read_text(encoding="utf-8"))
        reviewed["overrides"] = {"R25": {"by": "owner", "note": "keep it, we like the long version"},
                                 "R01": {"by": "owner", "note": "no"}}
        review.write_text(json.dumps(reviewed), encoding="utf-8")
        data = self.check("report", self.book, "--write")
        rules = self.rules(data)
        self.assertEqual(rules["R25"]["status"], "override")
        self.assertIn("overridden by owner: keep it", rules["R25"]["note"])
        self.assertEqual(data["score"]["overridden"], ["R25"])
        self.assertEqual(data["score"]["should_failed"], [])
        self.assertIn("overrides.R01: only an auto rule can be overridden by the owner", data["review_problems"])
        recorded = json.loads(run(APPROVAL, "record", self.book, "--by", "owner").stdout)
        self.assertEqual(recorded["manuscript_approval"]["overrides"], ["R25"])
        report = json.loads(run(AUDIT, self.book).stdout)
        self.assertIn("primary: the owner overrode R25", report["approval"]["warnings"])

    def test_far_too_long_is_a_must_failure(self):
        self.edit("brief/v02.md", "**Read-aloud time:** 2-3 minutes", "**Read-aloud time:** 1-1.5 minutes")
        data = self.check("report", self.book, ok=False)
        self.assertIn("R02", data["score"]["must_failed"])
        self.assertIn("beyond the 20% margin", self.rules(data)["R02"]["note"])

    def test_translation_margin(self):
        self.edit("brief/v02.md", "**Read-aloud time:** 2-3 minutes", "**Read-aloud time:** 1.5-2 minutes")
        data = self.check("translation", self.book, "--language", "ru")
        self.assertTrue(any("232 words, target 158-210 for ru: over by 22 words" in w for w in data["warnings"]))


class ReviewFileTests(Book):
    def write_review(self, data):
        (self.book / "checks/manuscript-v02.review.json").write_text(json.dumps(data), encoding="utf-8")

    def test_malformed_verdicts(self):
        reviewed = json.loads((self.book / "checks/manuscript-v02.review.json").read_text(encoding="utf-8"))
        reviewed["verdicts"]["R12"] = True
        reviewed["verdicts"]["R13"] = {"pass": True}
        reviewed["verdicts"]["R99"] = {"pass": True, "note": "?"}
        self.write_review(reviewed)
        data = self.check("report", self.book, ok=False)
        problems = data["review_problems"]
        self.assertIn('verdicts.R12: expected {"pass": true|false, "note": "..."}', problems)
        self.assertIn("verdicts.R13: a verdict needs a note that names the scene", problems)
        self.assertIn("verdicts.R99: no such rule", problems)
        self.assertEqual(self.rules(data)["R13"]["status"], "unscored")
        self.assertEqual(sorted(data["score"]["must_failed"]), ["R12", "R13"])

    def test_review_must_name_the_manuscript(self):
        reviewed = json.loads((self.book / "checks/manuscript-v02.review.json").read_text(encoding="utf-8"))
        del reviewed["manuscript"]
        self.write_review(reviewed)
        data = self.check("report", self.book, ok=False)
        self.assertIn('manuscript: name the reviewed text, "manuscript/v02.md"', data["review_problems"])
        self.assertEqual(self.rules(data)["R01"]["note"], "the review names no manuscript")


class NameTests(Book):
    def test_sentence_initial_word_is_not_a_variant(self):
        scenes = [{"id": "S01", "image": "", "paragraphs": ["“Dead end?” asked Dad. Dad laughs."]}]
        report = st.name_report(scenes, ["Dad"], "en")
        self.assertEqual(report["variants"], [])
        self.assertEqual(report["possible_variants"], [{"scene": "S01", "found": "Dead", "expected": "Dad"}])
        scenes[0]["paragraphs"].append("Then Daad waved.")
        self.assertEqual(st.name_report(scenes, ["Dad"], "en")["variants"][0]["found"], "Daad")

    def test_invented_name_must_be_in_the_brief(self):
        self.edit("manuscript/v02.md", "A little lizard with starry spots", "A little lizard called Mossbun")
        self.edit("manuscript/v02.md", "By the old stone tower, Glim's", "By the tower, Mossbun waves and Glim's")
        data = self.check("report", self.book, ok=False)
        self.assertIn("not in the brief's Names: Mossbun (S02, S04)", self.rules(data)["R21"]["note"])
        self.edit("brief/v02.md", "Dad (ru: папа)", "Dad (ru: папа); Mossbun (ru: Шуршунчик)")
        self.check("report", self.book)

    def test_register_names_count(self):
        self.edit("manuscript/v02.md", "A little lizard with starry spots", "A little lizard called Mossbun")
        self.edit("manuscript/v02.md", "By the old stone tower, Glim's", "By the tower, Mossbun waves and Glim's")
        (self.book / "characters").mkdir()
        (self.book / "characters/index.json").write_text(json.dumps(
            {"characters": [{"id": "mossbun", "name": "Mossbun"}]}), encoding="utf-8")
        self.check("report", self.book)
        self.edit("manuscript/v02.md", "Mossbun waves", "Mosbun waves")
        data = self.check("report", self.book, ok=False)
        self.assertIn("S04: Mosbun (expected Mossbun)", self.rules(data)["R21"]["note"])

    def test_rare_spelling_of_an_unlisted_name(self):
        scenes = [
            {"id": "S01", "image": "", "paragraphs": ["Тут Шуршунчик шуршит. И Шуршунчик спит."]},
            {"id": "S02", "image": "", "paragraphs": ["Там Шуршунчик ест, а Шуршанчик зевает."]},
        ]
        report = st.name_report(scenes, ["Мила"], "ru")
        self.assertEqual(report["variants"], [{"scene": "S02", "found": "Шуршанчик", "expected": "Шуршунчик"}])

    def test_translation_lookalike_at_sentence_start_is_a_warning(self):
        self.edit("manuscript/v02.ru.md", "Папа улыбается:", "Лёша улыбается:")
        data = self.check("translation", self.book, "--language", "ru")
        self.assertTrue(any("Лёша opens a sentence and looks like Лёва" in w for w in data["warnings"]), data["warnings"])
        self.assertFalse(any("Лёша" in p for p in data["problems"]), data["problems"])


class RefrainTests(unittest.TestCase):
    def test_short_call_counts_as_a_refrain(self):
        lines = ("Зверёк прыгает. Хлоп!", "Хлоп! Он прячется в траве.", "Вот и дом. Хлоп!")
        text = "\n\n".join(f"## S0{n} | Сцена | Картинка\n\n{line}" for n, line in enumerate(lines, 1))
        data = st.stats(text, "ru", 5)
        self.assertEqual(data["refrains"], [])
        self.assertEqual(data["calls"], ["хлоп"])


class SettingTests(Book):
    def test_setting_research(self):
        data = self.check("setting", self.book)
        self.assertTrue(data["ok"], data["problems"])
        self.assertEqual(data["sources"], 1)
        self.edit("references/setting-v01.md", "- **Not here:** a pine forest at night, owls, moss, snow, rivers.\n", "")
        self.edit("references/setting-v01.md", "- owner's words (synthetic)\n", "")
        data = self.check("setting", self.book / "references/setting-v01.md", ok=False)
        self.assertIn("missing section: Not here", data["problems"])
        self.assertTrue(any(p.startswith("## Sources lists no source") for p in data["problems"]))


class StatusTests(Book):
    def stages(self, data):
        return {s["stage"]: s["status"] for s in data["stages"]}

    def test_new_book_status(self):
        data = self.check("status", self.book)
        self.assertFalse(data["legacy"])
        self.assertEqual(self.stages(data)["brief"], "done")
        self.assertEqual(self.stages(data)["write"], "unchecked")
        self.assertTrue(data["next"].startswith("write:"))
        self.check("report", self.book, "--write")
        self.assertTrue(self.check("status", self.book)["next"].startswith("approve:"))
        run(APPROVAL, "record", self.book, "--by", "owner")
        data = self.check("status", self.book)
        self.assertEqual(self.stages(data)["approve"], "done")
        self.assertTrue(data["next"].startswith("translate: ru: missing"), data["next"])

    def test_legacy_book(self):
        shutil.rmtree(self.book / "brief")
        shutil.rmtree(self.book / "plan")
        (self.book / "story.md").write_text("# Notes\n\nA hike story.\n", encoding="utf-8")
        project = self.project()
        project["artifacts"] = {"brief": "story.md", "manuscript": "manuscript/v02.md"}
        self.save(project)
        data = self.check("status", self.book)
        self.assertTrue(data["legacy"])
        self.assertEqual(self.stages(data)["brief"], "missing")
        self.assertEqual(self.stages(data)["plan"], "skipped")
        self.assertIn("legacy-book route", data["next"])


class CastApprovalTests(Book):
    def board(self):
        for name in ("lev", "dad", "glim", "lineup"):
            (self.book / f"artbook/{name}.png").parent.mkdir(exist_ok=True)
            (self.book / f"artbook/{name}.png").write_bytes(name.encode())
        board = {"schema_version": 1, "version": "v01", "items": [
            {"id": "lev", "kind": "character", "title": "Lev", "image": "artbook/lev.png"},
            {"id": "dad", "kind": "character", "title": "Dad", "image": "artbook/dad.png"},
            {"id": "glim", "kind": "character", "title": "Glim", "image": "artbook/glim.png"},
        ]}
        (self.book / "artbook/board-v01.json").write_text(json.dumps(board), encoding="utf-8")
        project = self.project()
        project["artifacts"]["artbook_board"] = "artbook/board-v01.json"
        self.save(project)
        return board

    def test_cast_needs_turnarounds_and_a_lineup(self):
        board = self.board()
        done = run(APPROVAL, "record", self.book, "--cast", "--neutral-confirmed", "--by", "owner")
        self.assertEqual(done.returncode, 1)
        self.assertIn("no height line-up", done.stderr)
        board["items"].append({"id": "lineup", "kind": "scene", "title": "Cast line-up", "image": "artbook/lineup.png"})
        (self.book / "artbook/board-v01.json").write_text(json.dumps(board), encoding="utf-8")
        self.assertEqual(run(APPROVAL, "check", self.book, "--cast", "--quiet").stdout.strip(), "cast: missing")
        done = run(APPROVAL, "record", self.book, "--cast", "--neutral-confirmed", "--by", "owner",
                   "--date", "2026-12-20")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("lev: no expression sheet (a character card 'lev-expressions')",
                      json.loads(done.stdout)["warnings"])
        self.assertEqual(sorted(self.project()["cast_approval"]["items"]), ["dad", "glim", "lev", "lineup"])
        self.assertEqual(run(APPROVAL, "check", self.book, "--cast").returncode, 0)
        (self.book / "artbook/dad.png").write_bytes(b"taller")
        done = run(APPROVAL, "check", self.book, "--cast", "--quiet")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.strip(), "cast: stale (since the cast approval: dad changed)")
        report = json.loads(run(AUDIT, self.book).stdout)
        self.assertEqual(report["approval"]["cast"]["status"], "stale")
        self.assertIn("cast: since the cast approval: dad changed", report["approval"]["warnings"])


class EmotionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        register = {"characters": [{"id": "lev", "name": "Lev"}, {"id": "dad", "name": "Dad"}],
                    "scenes": {f"S0{n}": {"visible": [{"character": "lev", "state": "default"}]}
                               for n in range(1, 6)}}
        (self.root / "characters").mkdir()
        (self.root / "characters/index.json").write_text(json.dumps(register), encoding="utf-8")
        self.project = {"artifacts": {"characters": "characters/index.json"}}
        sys.path.insert(0, str(AUDIT.parent))
        import audit_project  # noqa: PLC0415

        self.audit = audit_project.audit_emotions

    def spec(self, scene, must_show, must_not=("Lev with the default sheet expression",)):
        folder = self.root / "scenes" / scene
        folder.mkdir(parents=True, exist_ok=True)
        lines = ["## Render brief", "", "Lev on the trail.", "", "## Must show", ""]
        lines += [f"- {item}" for item in must_show] + ["", "## Must not show", ""]
        lines += [f"- {item}" for item in must_not]
        (folder / "spec-v01.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_same_face_everywhere_is_flagged(self):
        for n in range(1, 6):
            self.spec(f"S0{n}", ["Emotion: Lev — smiling; arms at his sides"])
        report = self.audit(self.root, self.project)
        self.assertIn("lev: 'smiling' in 5 of 5 scene emotions; vary the expression with the text",
                      report["warnings"])
        self.assertEqual(report["problems"], [])
        self.assertEqual(self.audit(self.root, self.project, required=True)["problems"], report["warnings"])

    def test_varied_emotions_pass(self):
        emotions = ["curious; leans forward", "proud; chin up", "tired; shoulders down",
                    "worried; bites his lip", "happy; jumps"]
        for n, emotion in enumerate(emotions, 1):
            self.spec(f"S0{n}", [f"Emotion: Lev — {emotion}"])
        report = self.audit(self.root, self.project)
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["scenes"]["S02"]["lev"], {"emotion": "proud", "body": "chin up"})

    def test_missing_emotion_body_and_default_expression(self):
        self.spec("S01", ["Lev climbs"])
        self.spec("S02", ["Emotion: Lev — proud"])
        self.spec("S03", ["Emotion: Lev — curious; leans forward"], must_not=("a pine forest",))
        report = self.audit(self.root, self.project)
        self.assertIn("S01: scenes/S01/spec-v01.md gives lev no 'Emotion:' line in Must show", report["warnings"])
        self.assertIn("S02: lev has an emotion but no body language", report["warnings"])
        self.assertIn("S03: Must not show does not rule out the default sheet expression of lev (one bullet "
                      "naming lev and the default or turnaround face)", report["warnings"])
        self.assertEqual(report["missing_specs"], ["S04", "S05"])


class GateTests(Book):
    """Audit findings: checks bound to their inputs, failed musts, languages, freshness."""

    def approve_all(self):
        self.check("report", self.book, "--write")
        self.check("translation", self.book, "--language", "ru", "--write")
        self.assertEqual(run(APPROVAL, "record", self.book).returncode, 0)
        self.assertEqual(run(APPROVAL, "record", self.book, "--language", "ru").returncode, 0)

    def publish(self):
        done = run(AUDIT, self.book, "--require-approval", "--quiet")
        return done.returncode, done.stdout

    def test_failed_must_blocks_publication(self):
        self.approve_all()
        self.assertEqual(self.publish()[0], 0)
        review = self.book / "checks/manuscript-v02.review.json"
        data = json.loads(review.read_text(encoding="utf-8"))
        data["verdicts"]["R12"] = {"pass": False, "note": "S05: Lev climbs the steep stones alone"}
        review.write_text(json.dumps(data), encoding="utf-8")
        self.check("report", self.book, "--write", ok=False)
        code, out = self.publish()
        self.assertEqual(code, 1)
        self.assertIn("en: no current passing check for manuscript/v02.md", out)

    def test_changed_brief_makes_the_report_stale(self):
        self.approve_all()
        self.edit("brief/v02.md", "**Read-aloud time:** 2-3 minutes", "**Read-aloud time:** 5-6 minutes")
        code, out = self.publish()
        self.assertEqual(code, 1)
        self.assertIn("is stale: brief changed since", out)
        recorded = json.loads(run(APPROVAL, "record", self.book).stdout)
        self.assertNotIn("check", recorded["manuscript_approval"])
        self.assertIn("is stale: brief changed since", recorded["warnings"][0])

    def test_requested_language_without_translation(self):
        self.check("report", self.book, "--write")
        run(APPROVAL, "record", self.book)
        project = self.project()
        del project["translations"]
        self.save(project)
        code, out = self.publish()
        self.assertEqual(code, 1)
        self.assertIn("approval: ru: ru is requested but has no translation", out)
        done = run(APPROVAL, "check", self.book, "--language", "en", "--language", "fr", "--quiet")
        self.assertEqual(done.returncode, 1)
        self.assertIn("fr None: missing", done.stdout)
        self.edit("brief/v02.md", "- **Text:** new", "- **Text:** new\n- **Deferred languages:** ru")
        self.check("report", self.book, "--write")  # the brief changed: check again
        self.assertEqual(self.publish(), (0, "audit passed: 0 problems\n"))

    def test_changed_primary_makes_the_translation_stale(self):
        self.approve_all()
        text = (self.book / "manuscript/v02.md").read_text(encoding="utf-8")
        (self.book / "manuscript/v03.md").write_text(text.replace("is cool and green", "is warm and brown"),
                                                     encoding="utf-8")
        shutil.copy(self.book / "checks/manuscript-v02.review.json", self.book / "checks/manuscript-v03.review.json")
        self.edit("checks/manuscript-v03.review.json", "manuscript/v02.md", "manuscript/v03.md")
        project = self.project()
        project["artifacts"]["manuscript"] = "manuscript/v03.md"
        self.save(project)
        self.check("report", self.book, "--write")
        run(APPROVAL, "record", self.book)
        code, out = self.publish()
        self.assertEqual(code, 1)
        self.assertIn("ru: the primary text changed since this translation was approved", out)

    def test_record_refuses_unseen_words(self):
        shown = st.words_digest((self.book / "manuscript/v02.md").read_text(encoding="utf-8"))
        self.edit("manuscript/v02.md", "is cool and green", "is warm and brown")
        done = run(APPROVAL, "record", self.book, "--expect", shown)
        self.assertEqual(done.returncode, 1)
        self.assertIn("changed since it was shown to the owner", done.stderr)
        self.assertEqual(run(APPROVAL, "record", self.book, "--date", "2026-99-99").returncode, 1)

    def test_translation_needs_meaning_review_and_translated_fields(self):
        (self.book / "checks/manuscript-v02.ru.review.json").unlink()
        data = self.check("translation", self.book, "--language", "ru", ok=False)
        self.assertTrue(any(p.startswith("no bilingual review checks/manuscript-v02.ru.review.json")
                            for p in data["problems"]))
        self.edit("manuscript/v02.ru.md", "## S01 | Пруд под инжиром | Лёва и папа выходят от тенистого пруда под старым инжиром",
                  "## S01 | The fig tree pool | Lev and Dad set off from the shady pool under the old fig tree")
        data = self.check("translation", self.book, "--language", "ru", ok=False)
        self.assertIn("S01: image description copied from the primary, not translated", data["problems"])
        self.assertIn("S01: heading copied from the primary, not translated", data["problems"])
        self.edit("brief/v02.md", "Glim (ru: Глим)", "Glim")
        data = self.check("translation", self.book, "--language", "ru", ok=False)
        self.assertTrue(any(p.startswith("Names: no ru form for Glim") for p in data["problems"]))

    def test_a_failed_translation_check_can_be_redone(self):
        self.edit("manuscript/v02.ru.md", "Папа улыбается:", "Папа улыбается, папа улыбается, папа:")
        (self.book / "checks/manuscript-v02.ru.review.json").unlink()
        self.check("translation", self.book, "--language", "ru", "--write", ok=False)
        shutil.copy(FIXTURE / "library/glim-trail/checks/manuscript-v02.ru.review.json", self.book / "checks")
        self.edit("manuscript/v02.ru.md", "Папа улыбается, папа улыбается, папа:", "Папа улыбается:")
        self.assertTrue(self.check("translation", self.book, "--language", "ru", "--write")["replaced"])


class StructureTests(Book):
    def test_lower_level_scene_heading_fails(self):
        self.edit("manuscript/v02.md", "## S02 | Up through", "### S02 | Up through")
        data = self.check("report", self.book, ok=False)
        self.assertIn("line 13: scene heading must be '## S02 | Heading | Image description'",
                      self.rules(data)["R19"]["note"])
        done = run(SKILLS / "story-review/scripts/build_edition.py", self.book, "--preview",
                   "--output", self.root / "out.html")
        self.assertEqual(done.returncode, 1)
        self.assertIn("line 13", done.stderr)

    def test_heading_inside_a_scene_and_empty_scene(self):
        problems = st.manuscript_problems("# T\n\n## S01 | A | B\n\nText.\n\n### Note\n\n## S02 | C | D\n")
        self.assertIn("line 7: heading '### Note' inside scene S01; approval and the edition read it "
                      "differently: make it a scene or text", problems)
        self.assertIn("line 9: scene S02 has no text", problems)

    def test_comment_never_reaches_the_edition(self):
        self.edit("manuscript/v02.md", "Dad ties his boots.", "Dad ties his boots. <!-- editorial note -->")
        out = self.root / "edition"
        done = run(SKILLS / "story-review/scripts/build_edition.py", self.book, "--preview", "--external-assets",
                   "--output", out)
        self.assertEqual(done.returncode, 0, done.stderr)
        for path in out.rglob("*"):
            if path.is_file() and path.suffix in (".json", ".html"):
                self.assertNotIn("editorial note", path.read_text(encoding="utf-8"), path.name)


class ReadinessTests(Book):
    def test_draft_brief_is_not_ready(self):
        self.edit("brief/v02.md", "Status: confirmed", "Status: draft")
        data = self.check("report", self.book, ok=False)
        self.assertEqual(data["score"]["must_failed"], [])
        self.assertTrue(data["prerequisites"][0].startswith("brief brief/v02.md is not confirmed"))
        self.assertIn("Not ready:", run(CHECK, "report", self.book, "--write").stdout and
                      (self.book / "checks/manuscript-v02.md").read_text(encoding="utf-8"))

    def test_missing_plan_and_reordered_scenes(self):
        (self.book / "plan/concepts-v01.md").unlink()
        project = self.project()
        del project["artifacts"]["concepts"]
        self.save(project)
        data = self.check("report", self.book, ok=False)
        self.assertIn("no concepts: the owner chooses a concept in story-plan", data["prerequisites"])
        path = self.book / "plan/outline-v01.md"
        text = path.read_text(encoding="utf-8")
        s02 = next(line for line in text.splitlines() if line.startswith("| S02"))
        s03 = next(line for line in text.splitlines() if line.startswith("| S03"))
        path.write_text(text.replace(s02, "@@").replace(s03, s02).replace("@@", s03), encoding="utf-8")
        data = self.check("report", self.book, ok=False)
        self.assertTrue(any("differ from the outline's S01 S03 S02" in p for p in data["prerequisites"]))

    def test_supplied_text_skips_the_plan(self):
        self.edit("brief/v02.md", "- **Text:** new", "- **Text:** supplied")
        shutil.rmtree(self.book / "plan")
        project = self.project()
        del project["artifacts"]["concepts"], project["artifacts"]["outline"]
        self.save(project)
        self.assertEqual(self.check("report", self.book)["prerequisites"], [])

    def test_stale_brief_pointer(self):
        shutil.copy(self.book / "brief/v02.md", self.book / "brief/v03.md")
        data = self.check("report", self.book, ok=False)
        self.assertTrue(any(p.startswith("artifacts.brief points at brief/v02.md, but brief/v03.md is newer")
                            for p in data["prerequisites"]))

    def test_renamed_protagonist_fails(self):
        text = (self.book / "manuscript/v02.md").read_text(encoding="utf-8").replace("Lev", "Bob")
        (self.book / "manuscript/v02.md").write_text(text, encoding="utf-8")
        data = self.check("report", self.book, ok=False)
        self.assertIn("in the brief's Names but not in the text: Lev", self.rules(data)["R21"]["note"])


class AuditApprovalWarningTests(Book):
    def test_failed_check_and_early_renders(self):
        self.edit("brief/v02.md", "**Read-aloud time:** 2-3 minutes", "**Read-aloud time:** 1-1.5 minutes")
        self.check("report", self.book, "--write", ok=False)
        receipt = self.book / "renders/s01/attempts/v01.json"
        receipt.parent.mkdir(parents=True)
        receipt.write_text('{"status": "succeeded", "created_at": "2026-12-01T10:00:00Z"}', encoding="utf-8")
        run(APPROVAL, "record", self.book, "--by", "owner", "--date", "2026-12-20")
        report = json.loads(run(AUDIT, self.book).stdout)
        warnings = report["approval"]["warnings"]
        self.assertIn("primary: approved over failed rules in checks/manuscript-v02.json", warnings)
        self.assertIn("primary: 1 render receipt(s) predate the approval of 2026-12-20", warnings)
        self.assertTrue(report["passed"] if "passed" in report else True)


if __name__ == "__main__":
    unittest.main()
