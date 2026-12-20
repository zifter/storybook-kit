"""Regressions for the 0.11.0 follow-ups of the v0.8.0 skills audit: the illustration
chain (F23-F31), one release check (F32), the story P2s (F09, F16-F20), the
retrospective's approval events (F38), Studio-facing compatibility (F33, F35) and
drift checks (F17, F37). Every fixture is synthetic."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILLS = ROOT / "plugins/storybook-kit/skills"
PLUGIN = ROOT / "plugins/storybook-kit"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SKILLS / "story-write/scripts"))

from test_edition import jpeg, png, webp  # noqa: E402
import test_world_and_generation as wg  # noqa: E402  (not imported by name: no duplicate test run)

import story_text  # noqa: E402

STUB = """import shutil, sys
source, output = sys.argv[1], sys.argv[2]
shutil.copyfile(source, output)
"""


class Book(unittest.TestCase):
    """The Pigs book of test_world_and_generation, with its helpers."""

    write = wg.WorldAndGenerationTests.write
    cli = wg.WorldAndGenerationTests.cli
    world = wg.WorldAndGenerationTests.world
    book = wg.WorldAndGenerationTests.book

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "pigs"
        self.root.mkdir()
        self.book()

    def json_of(self, done):
        self.assertTrue(done.stdout.strip(), done.stderr)
        return json.loads(done.stdout)

    def compose(self, *args):
        return self.cli("story-render", "compose_prompt.py", *args)

    def stub(self, content: bytes, name="out"):
        """A command backend that copies `content` to the output path."""
        source = self.write(f"../{name}.bin", content)
        script = self.write(f"../{name}.py", STUB)
        return f"{sys.executable} {script} {source} {{output}}"

    def generate(self, *args):
        return self.cli("story-imagegen", "generate.py", *args)


class FrozenAttemptsTest(Book):
    """F26: a composition folder is never rewritten; candidates and scoped plans."""

    def test_a_board_revision_makes_a_new_folder_and_keeps_the_old_one(self):
        self.assertEqual(self.compose("S02").returncode, 0)
        first = self.root / "scenes/S02/attempts/v01"
        frozen = {name: (first / name).read_bytes() for name in ("prompt.md", "checks.json", "style.json",
                                                                  "spec.md", "inputs.json")}
        board_path = self.root / "artbook/board-v01.json"
        board = json.loads(board_path.read_text())
        board["version"] = "v02"
        self.write("artbook/board-v02.json", board)
        project = json.loads((self.root / "project.json").read_text())
        project["artifacts"]["artbook_board"] = "artbook/board-v02.json"
        self.write("project.json", project)
        done = self.compose("S02")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.json_of(done)["jobs"][0]["prompt"], "scenes/S02/attempts/v02/prompt.md")
        for name, content in frozen.items():
            self.assertEqual((first / name).read_bytes(), content, name)
        # Composing again with nothing changed reuses the latest folder.
        self.assertEqual(self.json_of(self.compose("S02"))["jobs"][0]["prompt"],
                         "scenes/S02/attempts/v02/prompt.md")

    def test_a_candidate_is_a_separate_job_and_scope_retires_the_rest(self):
        self.assertEqual(self.compose("S01", "S02").returncode, 0)
        done = self.compose("S02", "--candidate", "b")
        self.assertEqual(done.returncode, 0, done.stderr)
        plan = json.loads((self.root / "renders/plan.json").read_text())
        keys = sorted((job["id"], job["settings"].get("candidate") or "") for job in plan["jobs"])
        self.assertEqual(keys, [("s01", ""), ("s02", ""), ("s02", "b")])
        planned = self.json_of(self.cli("story-render", "plan_renders.py"))
        self.assertEqual(len(planned["jobs"]), 3)
        self.assertEqual(self.compose("S02", "--scope").returncode, 0)
        plan = json.loads((self.root / "renders/plan.json").read_text())
        self.assertEqual([job["id"] for job in plan["jobs"]], ["s02"])
        self.assertEqual(sorted(job["id"] for job in plan["retired"]), ["s01", "s02"])
        self.assertTrue(all("retired_at" in job for job in plan["retired"]))


class SpecChecksTest(Book):
    """F24: the anchor is checked, ignored sections are named, impossible visibility stops."""

    def spec(self, extra):
        self.write("scenes/S02/spec-v02.md", "# S02\n\n" + extra +
                   "## Render brief\n\nPip builds.\n\n## Must show\n\n- the hut\nstraw everywhere\n\n"
                   "## Must not show\n\n- a second sun\n")

    def test_anchor_must_be_in_the_approved_scene(self):
        self.spec("## Anchor\n\n> Pip built a straw hut.\n\n## Lighting\n\nwarm\n\n")
        done = self.compose("S02")
        self.assertEqual(done.returncode, 0, done.stderr)
        output = self.json_of(done)
        self.assertIn("'## lighting'", " ".join(output["warnings"]))
        checks = json.loads((self.root / "scenes/S02/attempts/v01/checks.json").read_text())
        self.assertEqual(checks["anchor"], "Pip built a straw hut.")
        self.assertIn("straw everywhere", checks["must_show"])
        self.spec("## Anchor\n\n> Pip built a brick house.\n\n")
        done = self.compose("S02")
        self.assertEqual(done.returncode, 1)
        self.assertIn("is not in the approved text of S02", done.stderr)

    def test_a_missing_anchor_is_a_warning(self):
        done = self.compose("S01")
        self.assertIn("has no '## Anchor'", " ".join(self.json_of(done)["warnings"]))

    def test_a_subject_shown_where_it_does_not_exist_stops_the_job(self):
        world = self.world()
        world["scenes"]["S01"]["visible"] = [{"subject": "straw-hut", "state": "absent"}]
        self.write("world/index.json", world)
        done = self.compose("S01")
        self.assertEqual(done.returncode, 1)
        self.assertIn("straw-hut is listed as visible", done.stderr)

    def test_a_state_without_a_prompt_uses_its_description(self):
        register = json.loads((self.root / "characters/index.json").read_text())
        register["characters"][0]["states"].append({"id": "muddy", "description": "covered in mud"})
        register["scenes"]["S02"]["visible"] = [{"character": "pip", "state": "muddy"}]
        self.write("characters/index.json", register)
        self.assertEqual(self.compose("S02").returncode, 0)
        prompt = (self.root / "scenes/S02/attempts/v01/prompt.md").read_text()
        self.assertIn("In this scene: covered in mud.", prompt)


class OutputFormatTest(Book):
    """F29: JPEG and WebP outputs are stored by their real format; a corrupt output is
    resolved as failed and the rest of the batch is reported."""

    def test_jpeg_and_webp_outputs_from_a_command_backend(self):
        self.compose("S01", "S02")
        for content, suffix, job in ((jpeg(40, 30), ".jpg", "s01"), (webp(b"VP8X", 40, 30), ".webp", "s02")):
            done = self.generate("--backend", "command", "--command", self.stub(content, job), "--limit", "1",
                                 "--only", job)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            result = self.json_of(done)["results"][0]
            self.assertEqual(result["status"], "succeeded")
            self.assertTrue(result["image"].endswith(suffix), result)

    def test_a_corrupt_output_fails_its_receipt_and_the_batch_still_reports(self):
        self.compose("S01")
        done = self.generate("--backend", "command", "--command", self.stub(b"not an image at all"),
                             "--limit", "1")
        self.assertEqual(done.returncode, 1)
        result = self.json_of(done)["results"][0]
        self.assertEqual(result["status"], "failed")
        self.assertIn("could not be stored", result["error"])
        self.assertTrue((self.root / result["unverified_output"]).is_file())
        receipt = json.loads((self.root / result["receipt"]).read_text())
        self.assertEqual(receipt["status"], "failed")


class BackendTest(Book):
    """F27: a result from another backend is reported, not reused or redone silently."""

    def test_other_backend_is_shown_in_the_dry_run(self):
        self.compose("S01")
        done = self.generate("--backend", "command", "--command", self.stub(wg.png((1, 2, 3))), "--limit", "1")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        receipt = json.loads((self.root / self.json_of(done)["results"][0]["receipt"]).read_text())
        self.assertEqual(receipt["effective"]["backend"], "command")
        same = self.json_of(self.generate("--backend", "command", "--command", receipt["effective"]["command"],
                                          "--limit", "1", "--dry-run"))
        self.assertEqual(same["skipped"], [{"id": "s01", "status": "reuse"}])
        other = self.json_of(self.generate("--backend", "openai", "--limit", "1", "--dry-run"))
        self.assertEqual(other["would_run"], [])
        self.assertEqual(other["skipped"][0]["status"], "other_backend")
        self.assertEqual(other["skipped"][0]["made_by"]["backend"], "command")
        rerun = self.json_of(self.generate("--backend", "openai", "--limit", "1", "--dry-run",
                                           "--rerun-other-backend"))
        self.assertEqual(rerun["would_run"], ["s01"])
        self.assertEqual(rerun["effective"]["s01"]["model"], "gpt-image-1")
        self.assertEqual(rerun["effective"]["s01"]["size"], "1536x1024")


class HostReceiptTest(Book):
    """F30: begin and finish share one receipt; inputs not sent are recorded."""

    def test_begin_then_finish_with_an_input_not_sent(self):
        self.compose("S01")
        begun = self.cli("story-imagegen", "record_attempt.py", "s01", "--begin")
        self.assertEqual(begun.returncode, 0, begun.stderr)
        receipt = self.json_of(begun)["receipt"]
        self.assertEqual(json.loads((self.root / receipt).read_text())["status"], "requested")
        again = self.cli("story-imagegen", "record_attempt.py", "s01", "--begin")
        self.assertEqual(again.returncode, 1)
        self.assertIn("unresolved call", again.stderr)
        image = self.write("../host.png", wg.png((9, 9, 9)))
        name = Path(receipt).stem
        done = self.cli("story-imagegen", "record_attempt.py", "s01", "--receipt", name, "--image", str(image),
                        "--not-sent", "wolf/default")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.json_of(done)["receipt"], receipt)
        stored = json.loads((self.root / receipt).read_text())
        self.assertEqual(stored["inputs_not_sent"], ["wolf/default"])
        planned = self.json_of(self.cli("story-render", "plan_renders.py"))["jobs"][0]
        self.assertEqual(planned["status"], "retry_needed")


class StudyBootstrapTest(Book):
    """F25: style studies can be planned before a style is chosen; --next lists the steps."""

    def test_from_an_empty_board_to_the_first_scene(self):
        board = json.loads((self.root / "artbook/board-v01.json").read_text())
        board["items"] = []
        board.pop("selected_style")
        self.write("artbook/board-v01.json", board)
        done = self.cli("story-render", "study_job.py", "--next")
        self.assertEqual(done.returncode, 1)
        report = self.json_of(done)
        self.assertEqual(report["next"]["step"], "style options")
        brief = self.write("../ink.md", "Ink and watercolor, quiet palette.")
        planned = self.cli("story-render", "study_job.py", "ink", "--kind", "style", "--brief", str(brief))
        self.assertEqual(planned.returncode, 0, planned.stderr)
        plan = json.loads((self.root / "renders/plan.json").read_text())
        self.assertEqual(plan["jobs"][0]["kind"], "style")
        self.assertEqual(plan["jobs"][0]["prompt"], "artbook/studies/ink/attempts/v01/prompt.md")
        sheet = self.cli("story-render", "study_job.py", "pip", "--kind", "character", "--brief", str(brief))
        self.assertEqual(sheet.returncode, 1)
        self.assertIn("No style is chosen yet", sheet.stderr)
        compose = self.compose("S01")
        self.assertEqual(compose.returncode, 1)
        self.assertIn("study_job.py <book> --next", compose.stderr)

    def test_a_character_sheet_uses_the_chosen_style(self):
        brief = self.write("../pip.md", "Turnaround sheet of Pip.")
        done = self.cli("story-render", "study_job.py", "pip", "--kind", "character", "--brief", str(brief))
        self.assertEqual(done.returncode, 0, done.stderr)
        job = json.loads((self.root / "renders/plan.json").read_text())["jobs"][0]
        self.assertEqual(job["style_used"], {"id": "ink", "revision": "v01"})
        self.assertEqual(job["inputs"][0]["role"], "style")
        self.assertIn("Ink and watercolor.", (self.root / job["prompt"]).read_text())


class SharedSchemaTest(Book):
    """F23: the audit, the composer and Studio use one board and register schema."""

    def test_place_cards_and_states_without_descriptions_are_valid(self):
        sys.path.insert(0, str(SKILLS / "story-render/scripts"))
        import board_schema  # noqa: PLC0415

        board = json.loads((self.root / "artbook/board-v01.json").read_text())
        board["items"].append({"id": "straw-hut", "kind": "place", "title": "The hut", "image": "artbook/pip.png"})
        register = json.loads((self.root / "characters/index.json").read_text())
        self.assertEqual(board_schema.board_problems(board), [])
        self.assertEqual(board_schema.register_problems(register, board), [])
        board["items"].append({"id": "Bad_ID", "kind": "landscape", "title": "", "image": "x.gif"})
        problems = " ".join(board_schema.board_problems(board))
        for text in ("id must be lowercase", "kind 'landscape'", "title is missing", ".jpg, .png or .webp"):
            self.assertIn(text, problems)
        register["characters"][0]["states"][0]["reference_item"] = "nobody"
        self.assertIn("reference_item nobody is not a card",
                      " ".join(board_schema.register_problems(register, board)))


class ReleaseTest(Book):
    """F31, F32: verified assets at build, aligned single-language builds, one release check."""

    def illustrated(self, receipt_sha=None):
        image = wg.png((10, 20, 30))
        self.write("assets/s01.png", image)
        import hashlib

        digest = hashlib.sha256(image).hexdigest()
        self.write("renders/s01/attempts/v01.json", {
            "schema_version": 1, "status": "succeeded",
            "result": {"path": "assets/s01.png", "sha256": receipt_sha or digest}})
        project = json.loads((self.root / "project.json").read_text())
        project["artifacts"]["render_inventory"] = "inventory.json"
        project["artifacts"]["manuscript"] = "one.md"
        self.write("project.json", project)
        self.write("one.md", "# Pigs\n\n## S01 | Summer | Three pigs\n\nThree pigs played.\n")
        self.write("inventory.json", {"schema_version": 1, "assets": [
            {"id": "s01", "kind": "scene",
             "selected": {"image": "assets/s01.png", "attempt": "renders/s01/attempts/v01.json"}}]})

    def build(self, *args):
        output = self.root.parent / f"out-{len(list(self.root.parent.glob('out-*')))}.html"
        return self.cli("story-review", "build_edition.py", "--output", str(output), *args), output

    def test_a_selection_must_match_its_receipt(self):
        self.illustrated()
        done, _ = self.build()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.illustrated(receipt_sha="0" * 64)
        done, _ = self.build()
        self.assertEqual(done.returncode, 1)
        self.assertIn("is not the result of renders/s01/attempts/v01.json", done.stderr)
        done, output = self.build("--preview")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("left out", done.stderr)
        self.assertNotIn("<figure", output.read_text())

    def test_a_text_file_named_png_is_not_an_illustration(self):
        self.illustrated()
        self.write("assets/s01.png", b"plain text")
        done, _ = self.build()
        self.assertEqual(done.returncode, 1)
        self.assertIn("is not a PNG, JPEG or WebP image", done.stderr)

    def test_the_default_edition_has_a_head_and_its_language(self):
        self.illustrated()
        project = json.loads((self.root / "project.json").read_text())
        project["language"] = "en"
        self.write("project.json", project)
        done, output = self.build()
        self.assertEqual(done.returncode, 0, done.stderr)
        html = output.read_text()
        self.assertIn('<html lang="en"><head>', html)
        self.assertIn("</title></head><body>", html)

    def test_a_translation_with_a_dropped_scene_does_not_build_alone(self):
        self.illustrated()
        project = json.loads((self.root / "project.json").read_text())
        project["language"] = "en"
        project["translations"] = [{"language": "ru", "title": "Поросята", "manuscript": "two.ru.md"}]
        self.write("project.json", project)
        self.write("one.md", "# Pigs\n\n## S01 | Summer | Three pigs\n\nThree pigs played.\n\n"
                             "## S02 | Straw | A hut\n\nPip built a hut.\n")
        self.write("two.ru.md", "# Поросята\n\n## S01 | Лето | Три поросёнка\n\nТри поросёнка играли.\n")
        done, _ = self.build("--language", "ru", "--preview")
        self.assertEqual(done.returncode, 0, done.stderr)
        done, _ = self.build("--language", "ru")
        self.assertEqual(done.returncode, 1)
        self.assertIn("differ from the primary scenes S01 S02", done.stderr)

    def test_release_refuses_without_approvals_and_names_every_reason(self):
        self.illustrated()
        audit = self.cli("story-review", "audit_project.py", "--release", "--quiet")
        self.assertEqual(audit.returncode, 1)
        self.assertIn("approval: primary: manuscript one.md is not approved", audit.stdout)
        self.assertIn("catalog: missing catalog field: genre", audit.stdout)
        done, output = self.build("--release")
        self.assertEqual(done.returncode, 1)
        self.assertIn("the release check failed", done.stderr)
        self.assertFalse(output.exists())

    def test_release_checks_compatibility_and_the_contact_sheet(self):
        project = json.loads((self.root / "project.json").read_text())
        project["id"] = "other-name"
        project["artifacts"]["contact_sheet"] = "sheet.jpg"
        self.write("project.json", project)
        report = self.json_of(self.cli("story-review", "audit_project.py"))
        warnings = " ".join(report["compatibility"]["warnings"])
        self.assertIn("differs from the folder name 'pigs'", warnings)
        self.assertIn("must be the HTML gallery", warnings)


class TranslatedBookTest(Book):
    """F17: a translated book names its primary language."""

    def test_a_translation_without_a_primary_language_fails(self):
        project = json.loads((self.root / "project.json").read_text())
        project["translations"] = [{"language": "ru", "title": "Поросята", "manuscript": "manuscript.md"}]
        self.write("project.json", project)
        report = self.json_of(self.cli("story-review", "audit_project.py"))
        self.assertIn("needs the primary language", " ".join(report["translations"]["problems"]))

    def test_language_tag_grammar_is_the_same_everywhere(self):
        sys.path.insert(0, str(SKILLS / "story-review/scripts"))
        import project_files  # noqa: PLC0415

        studio = (PLUGIN / "studio/storybook_studio/library.py").read_text()
        self.assertEqual(story_text.LANGUAGE.pattern, project_files.LANGUAGE.pattern)
        compact = re.sub(r"\s+", "", story_text.LANGUAGE.pattern)
        studio_pattern = "".join(re.findall(r'r"([^"]+)"', studio.split("LANGUAGE = re.compile(")[1].split(")\n")[0]))
        self.assertEqual(studio_pattern, compact)


class StoryRulesFollowupsTest(unittest.TestCase):
    """F09, F16, F18, F19, F20 in the brief parser and the text statistics."""

    def brief(self, **fields):
        base = {
            "Reader": "Sam, 9 and Mia, 3", "Occasion": "bedtime", "Read-aloud time": "3 minutes",
            "Languages": "en", "Genre": "adventure", "Setting": "a garden", "Plot type": "small quest",
            "Real places": "none", "Real people": "none", "Cast": "Mia; Sam", "Likeness": "generic",
            "Companions": "none", "Franchise requests": "none", "Tone": "warm", "Avoid": "none",
            "Names": "Mia; Sam", "Style reference": "propose options and ask",
        }
        base.update(fields)
        lines = "\n".join(f"- **{key}:** {value}" for key, value in base.items() if value is not None)
        return story_text.parse_brief(f"# Brief\n\nStatus: confirmed 2026-12-20\n\n{lines}\n\n## Open questions\n\n- none\n")

    def test_supplied_text_needs_fewer_fields(self):
        brief = self.brief(Text="supplied", Genre=None, Tone=None, **{"Plot type": None, "Read-aloud time": None})
        self.assertEqual(brief["problems"], [])
        brief = self.brief(Genre=None)
        self.assertIn("missing field: Genre", brief["problems"])

    def test_profiles(self):
        self.assertEqual(self.brief()["profile"], "narrative")
        self.assertEqual(self.brief(Profile="lyrical")["profile"], "lyrical")
        self.assertIn("Profile: expected one of", " ".join(self.brief(Profile="supplied")["problems"]))

    def test_youngest_reader(self):
        self.assertEqual(self.brief()["reader_age"], 3)

    def test_ceiling_range_and_about(self):
        ceiling = self.brief(**{"Read-aloud time": "up to 3 minutes"})
        self.assertEqual(ceiling["read_aloud_kind"], "ceiling")
        self.assertEqual(ceiling["targets"]["en"]["words"], [195, 390])
        self.assertEqual(ceiling["targets"]["en"]["limit"], [0, 390])
        self.assertEqual(self.brief(**{"Read-aloud time": "до 3 минут"})["read_aloud_kind"], "ceiling")
        self.assertEqual(self.brief(**{"Read-aloud time": "2-3 minutes"})["read_aloud_kind"], "range")
        self.assertEqual(self.brief()["read_aloud_kind"], "about")
        self.assertIsNone(self.brief(**{"Read-aloud time": "0 minutes"})["read_aloud_minutes"])

    def test_cjk_sentences_and_one_scene_refrains(self):
        data = story_text.stats("# 书\n\n## S01 | 夜 | 星星\n\n孩子看着星星。小猫睡着了。\n", "zh")
        self.assertEqual(data["sentences"], 2)
        self.assertFalse(data["segmented"])
        one = "# Book\n\n## S01 | One | A field\n\n" + "Hop hop over the hill. " * 3 + "\n"
        self.assertEqual(story_text.stats(one, "en")["refrains"], [])


class ProfileReportTest(unittest.TestCase):
    """F16, F18, F20 in story_check.py report on a copy of the Glim fixture."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.book = Path(temporary.name) / "glim-trail"
        shutil.copytree(HERE / "fixtures/story/library/glim-trail", self.book)

    def report(self):
        done = subprocess.run([sys.executable, "-B", str(SKILLS / "story-write/scripts/story_check.py"),
                               "report", str(self.book)], capture_output=True, text=True, check=False)
        return done, json.loads(done.stdout) if done.stdout.strip().startswith("{") else None

    def test_the_report_names_its_age_source_and_profile(self):
        done, data = self.report()
        self.assertIsNotNone(data, done.stderr)
        self.assertEqual(data["profile"], "narrative")
        self.assertEqual(data["age"]["source"], "brief Reader (youngest reader)")

    def test_a_lyrical_profile_makes_the_hero_rules_advisory(self):
        brief = sorted((self.book / "brief").glob("v*.md"))[-1]
        text = brief.read_text(encoding="utf-8")
        brief.write_text(text.replace("- **Text:**", "- **Profile:** lyrical\n- **Text:**")
                         if "- **Text:**" in text else text.replace("## Open questions",
                                                                    "- **Profile:** lyrical\n\n## Open questions"),
                         encoding="utf-8")
        _, data = self.report()
        advisory = {rule["id"] for rule in data["rules"] if rule.get("advisory")}
        self.assertTrue({"R05", "R06", "R07"} <= advisory, advisory)
        self.assertEqual(data["profile"], "lyrical")


class ApprovalHistoryTest(Book):
    """F38: every approval is an event with its time; the retro compares times."""

    def test_record_appends_events_and_the_retro_uses_them(self):
        self.write("manuscript.md", wg.MANUSCRIPT)
        receipt = {"schema_version": 1, "status": "failed", "created_at": "2026-12-20T08:00:00+00:00"}
        self.write("renders/s01/attempts/v01.json", receipt)
        self.write("renders/s02/attempts/v01.json", {"schema_version": 1, "status": "failed"})
        approve = SKILLS / "story-approve/scripts/approval.py"
        for _ in range(2):
            done = subprocess.run([sys.executable, "-B", str(approve), "record", str(self.root), "--date",
                                   "2026-12-20"], capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stderr)
        history = json.loads((self.root / "project.json").read_text())["approval_history"]
        self.assertEqual([event["kind"] for event in history], ["manuscript", "manuscript"])
        self.assertTrue(all("recorded_at" in event for event in history))
        retro = subprocess.run([sys.executable, "-B", str(SKILLS / "story-retro/scripts/retro.py"), "timeline",
                                str(self.root), "--no-audit"], capture_output=True, text=True, check=False)
        self.assertEqual(retro.returncode, 0, retro.stderr)
        signals = {s["kind"]: s for s in json.loads(retro.stdout)["signals"]}
        # The same-day call before the recorded time is caught; the undated one is apart.
        self.assertEqual(signals["renders_before_approval"]["evidence"], ["renders/s01/attempts/v01.json"])
        self.assertEqual(signals["undated_receipts"]["evidence"], ["renders/s02/attempts/v01.json"])


class DocumentationDriftTest(unittest.TestCase):
    def test_profiles_table_matches_the_rules_data(self):
        data = json.loads((SKILLS / "story-write/references/story-rules.json").read_text(encoding="utf-8"))
        text = (SKILLS / "story-write/references/story-rules.md").read_text(encoding="utf-8")
        section = text.split("## Profiles", 1)[1].split("\n## ", 1)[0]
        rows = dict(re.findall(r"^\| `([a-z]+)` \| ([^|]+) \|", section, re.MULTILINE))
        ids = {rule["id"] for rule in data["rules"]}

        def expand(cell):
            found = []
            for part in re.findall(r"R\d\d(?:-R\d\d)?", cell):
                if "-" in part:
                    low, high = (int(x[1:]) for x in part.split("-"))
                    found += [f"R{n:02d}" for n in range(low, high + 1)]
                else:
                    found.append(part)
            return found

        self.assertEqual(set(rows), set(data["profiles"]))
        for name, profile in data["profiles"].items():
            self.assertEqual(expand(rows[name]), profile["advisory"], name)
            self.assertTrue(set(profile["advisory"]) <= ids)

    def test_one_release_procedure_is_linked_from_every_stage_that_releases(self):
        release = SKILLS / "story-workflow/references/release.md"
        self.assertIn("audit_project.py", release.read_text(encoding="utf-8"))
        self.assertIn("--release", release.read_text(encoding="utf-8"))
        for skill in ("story-workflow", "story-review", "story-studio"):
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("release.md", text, skill)

    def test_every_skill_starts_with_inputs_stops_and_outputs(self):
        """F37: each SKILL.md opens with what it needs, when it stops and what it leaves."""
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            text = path.read_text(encoding="utf-8").split("---", 2)[2]
            head = text[: text.find("\n## ", text.find("## At a glance") + 1)] if "## At a glance" in text else ""
            with self.subTest(skill=path.parent.name):
                self.assertIn("## At a glance", text)
                for label in ("**Needs:**", "**Stop when:**", "**Leaves:**"):
                    self.assertIn(label, head)


if __name__ == "__main__":
    unittest.main()
