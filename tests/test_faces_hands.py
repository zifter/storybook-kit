"""Regressions for v0.12.0: a book with the same face across scenes or mirrored hands
cannot pass the gates (QC gap F1-F8). The fixture tests/fixtures/same-face-book is
synthetic: generated placeholder PNGs, no photos, no real people."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILLS = ROOT / "plugins/storybook-kit/skills"
FIXTURE = HERE / "fixtures/same-face-book/library/same-face-book"
AUDIT = SKILLS / "story-review/scripts/audit_project.py"
BUILD = SKILLS / "story-review/scripts/build_edition.py"
REVIEW = SKILLS / "story-review/scripts/review_record.py"
COMPOSE = SKILLS / "story-render/scripts/compose_prompt.py"
APPROVAL = SKILLS / "story-approve/scripts/approval.py"
RETRO = SKILLS / "story-retro/scripts/retro.py"
RECORD = SKILLS / "story-imagegen/scripts/record_attempt.py"
sys.path.insert(0, str(SKILLS / "story-render/scripts"))
sys.path.insert(0, str(HERE))

import expressions  # noqa: E402

PURSED = {"brows": "one raised", "gaze": "sideways", "mouth": "pursed 'o'", "tilt": "left"}
VARIED = [
    {"brows": "level", "gaze": "up", "mouth": "closed smile", "tilt": "straight"},
    {"brows": "raised", "gaze": "at Kid", "mouth": "wide grin", "tilt": "back"},
    PURSED,
    {"brows": "high", "gaze": "forward", "mouth": "open", "tilt": "back"},
    {"brows": "soft", "gaze": "at Kid", "mouth": "laughing", "tilt": "right"},
    {"brows": "low", "gaze": "down", "mouth": "closed", "tilt": "forward"},
]


def run(script, *args, env=None):
    return subprocess.run([sys.executable, "-B", str(script), *map(str, args)],
                          capture_output=True, text=True, check=False, env=env)


class SameFaceBook(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.book = Path(temporary.name).resolve() / "same-face-book"
        shutil.copytree(FIXTURE, self.book)

    def read(self, relative):
        return json.loads((self.book / relative).read_text(encoding="utf-8"))

    def write(self, relative, data):
        path = self.book / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) if not isinstance(data, str) else data,
                        encoding="utf-8")

    def audit(self, *flags):
        done = run(AUDIT, self.book, *flags, "--quiet")
        return done.returncode, done.stdout.splitlines()

    def record(self, scene):
        return self.read(f"renders/{scene.lower()}/attempts/v01.review.json")

    def save_record(self, scene, record):
        self.write(f"renders/{scene.lower()}/attempts/v01.review.json", record)

    def fix_everything(self):
        """The control book: varied faces, independent reviewers, correct hands, S06 reviewed."""
        source = self.record("S05")
        for index, scene in enumerate(["S01", "S02", "S03", "S04", "S05", "S06"]):
            if scene == "S06":
                record = json.loads(json.dumps(source))
                receipt = self.read("renders/s06/attempts/v01.json")
                checks = self.read("scenes/S06/attempts/v01/checks.json")
                record.update(scene="S06", receipt="renders/s06/attempts/v01.json",
                              image=receipt["result"]["path"], image_sha256=receipt["result"]["sha256"])
                record["hands"] = [{"character": who, "visible": 2, "fingers": [5, 5], "left_right_clear": True,
                                    "palm_side_consistent": True, "mirrored_copy": False, "verdict": "pass"}
                                   for who in ("papa", "kid")]
                record["checks"] = [{"check": line, "verdict": "pass", "observation": "seen"}
                                    for key in ("must_show", "hands", "continuity", "must_not_show")
                                    for line in checks[key]]
            else:
                record = self.record(scene)
            record["reviewer"]["session"] = "review-session-7"
            record["faces"][0]["observed"] = VARIED[index]
            for hand in record["hands"]:
                hand.update(left_right_clear=True, mirrored_copy=False)
            self.save_record(scene, record)


class GateTests(SameFaceBook):
    def test_the_fixture_fails_release_for_each_defect(self):
        code, lines = self.audit("--release")
        self.assertEqual(code, 1)
        self.assertIn("faces: papa: same face (one raised, sideways, pursed o) in 5 of 5 scenes "
                      "(S01, S02, S03, S04, S05); vary the expression with the text", lines)
        self.assertIn("review: S06: selected image has no review record (renders/s06/attempts/v01.review.json)",
                      lines)
        self.assertIn("review: S02: reviewed by the generating session (gen-session-1); a fresh-eyes reviewer "
                      "must be another agent session", lines)
        self.assertIn("review: S04: kid hands fail (mirrored copy, left/right unclear)", lines)

    def test_without_the_flag_review_findings_are_warnings(self):
        report = json.loads(run(AUDIT, self.book).stdout)
        self.assertEqual(report["review"]["problems"], [])
        self.assertIn("S04: kid hands fail (mirrored copy, left/right unclear)", report["review"]["warnings"])
        self.assertEqual(report["review"]["missing"], ["S06"])
        code, lines = self.audit("--require-review")
        self.assertEqual(code, 1)
        self.assertTrue(any(line.startswith("faces: papa: same face") for line in lines))

    def test_the_control_book_passes_the_review_and_emotion_gates(self):
        self.fix_everything()
        code, lines = self.audit("--require-review", "--require-emotions")
        self.assertEqual((code, lines), (0, ["audit passed: 0 problems"]))
        done = run(REVIEW, "check", self.book, "--quiet")
        self.assertEqual(done.returncode, 0, done.stdout)
        _, lines = self.audit("--release")
        self.assertFalse([line for line in lines if line.startswith(("review:", "faces:", "emotions:"))], lines)

    def test_the_selected_image_must_be_the_reviewed_one(self):
        self.fix_everything()
        record = self.record("S03")
        record["image_sha256"] = "0" * 64
        self.save_record("S03", record)
        _, lines = self.audit("--require-review")
        self.assertIn("review: S03: the review record is for other image bytes than the selected image "
                      "(image_sha256 differs)", lines)

    def test_a_missing_face_a_failed_check_and_an_owner_override(self):
        self.fix_everything()
        record = self.record("S03")
        record["faces"] = record["faces"][:1]
        line = record["checks"][0]["check"]
        record["checks"][0]["verdict"] = "fail"
        self.save_record("S03", record)
        _, lines = self.audit("--require-review")
        self.assertIn("review: S03: no faces entry for kid, who is visible", lines)
        self.assertIn(f"review: S03: check failed: '{line}'", lines)
        record["overrides"] = [{"check": line, "by": "owner", "note": "the owner keeps this pose"}]
        self.save_record("S03", record)
        _, lines = self.audit("--require-review")
        self.assertFalse([entry for entry in lines if "check failed" in entry])
        record["overrides"] = [{"check": line, "by": "agent", "note": "looks fine"}]
        self.save_record("S03", record)
        _, lines = self.audit("--require-review")
        self.assertTrue([entry for entry in lines if "check failed" in entry])
        self.assertIn('review: S03: an override needs "by": "owner" and a note with what the owner said', lines)

    def test_a_reviewer_who_names_a_repeated_face_fails_it(self):
        self.fix_everything()
        record = self.record("S04")
        record["faces"][0]["same_as"] = ["S03"]
        self.save_record("S04", record)
        _, lines = self.audit("--require-review")
        self.assertIn("review: S04: papa's face repeats S03 (reviewer)", lines)

    def test_a_face_that_misses_the_plan_fails(self):
        self.fix_everything()
        record = self.record("S01")
        record["faces"][0]["matches_plan"] = False
        self.save_record("S01", record)
        _, lines = self.audit("--require-review")
        self.assertIn("review: S01: papa's face does not match the plan (planned calm, observed level, up, "
                      "closed smile, straight)", lines)

    def test_an_unknown_generator_session_fails(self):
        self.fix_everything()
        receipt = self.read("renders/s01/attempts/v01.json")
        del receipt["generator_session"]
        self.write("renders/s01/attempts/v01.json", receipt)
        record = self.record("S01")
        record["generator_session"] = None
        self.save_record("S01", record)
        _, lines = self.audit("--require-review")
        self.assertTrue(any("S01: the generator session is unknown" in line for line in lines), lines)

    def test_build_edition_release_refuses(self):
        output = self.book / "editions/v01"
        done = run(BUILD, self.book, "--release", "--external-assets", "--output", output)
        self.assertEqual(done.returncode, 1)
        self.assertIn("review: S06: selected image has no review record", done.stderr)
        self.assertIn("faces: papa: same face", done.stderr)
        self.assertFalse(output.exists())

    def test_release_check_includes_emotions(self):
        sys.path.insert(0, str(AUDIT.parent))
        import audit_project  # noqa: PLC0415

        spec = self.book / "scenes/S02/spec-v01.md"
        spec.write_text(spec.read_text().replace("- Emotion: Kid — happy; grinning up at the lantern\n", ""))
        sections = {section for section, _ in audit_project.release_check(self.book)}
        self.assertTrue({"emotions", "review", "faces"} <= sections)


class EmotionFamilyTests(SameFaceBook):
    def test_one_face_under_four_labels_fails_release(self):
        for scene, label in zip(("S03", "S04", "S05", "S06"), ("puzzled", "curious", "thinking", "wondering")):
            spec = self.book / f"scenes/{scene}/spec-v01.md"
            text = spec.read_text()
            start = text.index("- Emotion: Papa — ") + len("- Emotion: Papa — ")
            end = text.index(";", start)
            spec.write_text(text[:start] + label + text[end:])
        _, lines = self.audit("--release")
        self.assertIn("emotions: papa: one face 'thinking' (curious, puzzled, thinking, wondering) in 4 of 6 "
                      "scene emotions; vary the expression with the text", lines)
        self.assertIn("emotions: papa: one face 'thinking' in 4 scenes in a row (S03-S06); vary the expression "
                      "with the text", lines)

    def test_a_vague_must_not_show_does_not_rule_out_the_default_face(self):
        spec = self.book / "scenes/S01/spec-v01.md"
        text = spec.read_text()
        text = text.replace("- Papa with the default face of the turnaround sheet; any expression other than calm",
                            "- exaggerated expressions")
        spec.write_text(text)
        _, lines = self.audit("--require-emotions")
        self.assertIn("emotions: S01: Must not show does not rule out the default sheet expression of papa "
                      "(one bullet naming papa and the default or turnaround face)", lines)

    def test_families_and_hands_words(self):
        self.assertEqual({expressions.family(w) for w in ("puzzled", "curious", "Thinking", "wondering")},
                         {"thinking"})
        self.assertEqual(expressions.family("озадаченный"), "thinking")
        self.assertEqual(expressions.family("unhappy"), "sad")
        self.assertEqual(expressions.family("wonderstruck"), "surprised")
        self.assertEqual(expressions.family("brave"), "brave")
        names = {"миша": "misha", "papa": "papa"}
        self.assertEqual(expressions.hands_needed(["Миша толкает камень обеими руками."], ["misha", "papa"], names),
                         ["misha"])
        self.assertEqual(expressions.hands_needed(["Papa looks at the sky. Миша спит."], ["misha", "papa"], names),
                         [])


class ComposeTests(SameFaceBook):
    def test_expression_sheet_neutral_identity_and_faces_block(self):
        done = run(COMPOSE, self.book, "S04")
        self.assertEqual(done.returncode, 0, done.stderr)
        folder = self.book / json.loads(done.stdout)["jobs"][0]["prompt"].rsplit("/", 1)[0]
        inputs = json.loads((folder / "inputs.json").read_text())["inputs"]
        self.assertIn({"role": "expressions", "id": "papa-expressions"},
                      [{k: i[k] for k in ("role", "id")} for i in inputs])
        self.assertIn("kid-expressions", [i["id"] for i in inputs])
        prompt = (folder / "prompt.md").read_text()
        self.assertIn("Papa (default): match face shape, hair, proportions and clothing; do not copy the facial "
                      "expression or head tilt from this sheet.", prompt)
        self.assertIn("Kid expression sheet: use only the row labelled 'determined' for the face.", prompt)
        characters = prompt.index("CHARACTERS IN THE FRAME")
        faces = prompt.index("FACES AND BODY")
        must = prompt.index("MUST SHOW")
        self.assertLess(characters, faces)
        self.assertLess(faces, must)
        self.assertIn("- Kid: determined; both hands flat on the stone, leaning in.", prompt[faces:must])
        self.assertIn("Draw Kid's hands as a distinct left and right hand", prompt[faces:must])
        self.assertNotIn("Emotion:", prompt[must:])
        checks = json.loads((folder / "checks.json").read_text())
        self.assertEqual(checks["hands"], ["Kid's hands: five fingers each, left/right and palm side consistent "
                                           "with the action, no mirrored copies"])
        self.assertIn("Kid (kid/default) matches the reference's identity (face shape, hair, clothes), with the "
                      "expression from the spec", checks["must_show"])
        self.assertEqual({p["character"]: p["hands"] for p in checks["people"]}, {"papa": False, "kid": True})


    def test_a_turnaround_study_asks_for_a_neutral_face(self):
        brief = self.book.parent / "papa-sheet.md"
        brief.write_text("Papa turnaround sheet: front, three-quarter, profile, back, face close-up.\n")
        done = run(SKILLS / "story-render/scripts/study_job.py", self.book, "papa-v2", "--kind", "character",
                   "--brief", brief)
        self.assertEqual(done.returncode, 0, done.stderr)
        prompt = (self.book / json.loads(done.stdout)["prompt"]).read_text()
        self.assertIn("neutral, relaxed face: level brows, eyes forward, mouth closed and relaxed", prompt)
        done = run(SKILLS / "story-render/scripts/study_job.py", self.book, "papa-expr", "--kind", "expressions",
                   "--brief", brief)
        self.assertNotIn("neutral, relaxed face", (self.book / json.loads(done.stdout)["prompt"]).read_text())


class ReviewFlowTests(SameFaceBook):
    def test_blind_pass_first_then_compare(self):
        (self.book / "renders/s06/attempts/v01.review.json").unlink(missing_ok=True)
        done = run(REVIEW, "start", self.book, "S06", "--session", "gen-session-1")
        self.assertEqual(done.returncode, 1)
        self.assertIn("generated this image", done.stderr)
        done = run(REVIEW, "start", self.book, "S06", "--session", "review-9", "--agent", "codex")
        self.assertEqual(done.returncode, 0, done.stderr)
        record = self.read("renders/s06/attempts/v01.review.json")
        self.assertEqual(record["generator_session"], "gen-session-1")
        self.assertEqual([f["character"] for f in record["faces"]], ["papa", "kid"])
        self.assertNotIn("planned", json.dumps(record))
        self.assertEqual(record["checks"], [])
        self.assertEqual([h["character"] for h in record["hands"]], ["papa", "kid"])
        done = run(REVIEW, "compare", self.book, "S06")
        self.assertEqual(done.returncode, 1)
        self.assertIn("describe what the image shows first", done.stderr)
        record["faces"][0]["observed"] = VARIED[5]
        record["faces"][1]["face_visible"] = False
        record["faces"][1]["note"] = "asleep, face turned into Papa's shoulder"
        record["hands"][0].update(visible=2, fingers=[5, 5], left_right_clear=True, palm_side_consistent=True,
                                  mirrored_copy=False, verdict="pass")
        record["hands"][1].update(visible=0, fingers=[], left_right_clear=True, palm_side_consistent=True,
                                  mirrored_copy=False, verdict="pass", note="hands tucked under Papa's arm")
        self.save_record("S06", record)
        done = run(REVIEW, "compare", self.book, "S06")
        self.assertEqual(done.returncode, 0, done.stderr)
        record = self.read("renders/s06/attempts/v01.review.json")
        self.assertEqual(record["faces"][0]["planned"], "tired")
        self.assertTrue(record["checks"])
        self.assertTrue(all(c["verdict"] is None for c in record["checks"]))
        done = run(REVIEW, "check", self.book, "--scene", "S06", "--quiet")
        self.assertEqual(done.returncode, 1)
        self.assertIn("review: S06: papa: matches_plan must be true or false (compare with the plan)", done.stdout)


class CastNeutralTests(SameFaceBook):
    def test_cast_approval_needs_the_neutral_confirmation(self):
        done = run(APPROVAL, "record", self.book, "--cast", "--by", "owner")
        self.assertEqual(done.returncode, 1)
        self.assertIn("--neutral-confirmed", done.stderr)
        done = run(APPROVAL, "record", self.book, "--cast", "--neutral-confirmed", "--by", "owner",
                   "--date", "2026-12-20")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIs(self.read("project.json")["cast_approval"]["neutral_faces_confirmed"], True)
        self.assertEqual(run(APPROVAL, "check", self.book, "--cast").returncode, 0)
        project = self.read("project.json")
        del project["cast_approval"]["neutral_faces_confirmed"]
        self.write("project.json", project)
        done = run(APPROVAL, "check", self.book, "--cast", "--quiet")
        self.assertEqual(done.returncode, 1)
        self.assertTrue(done.stdout.startswith("cast: unconfirmed (the owner has not confirmed"), done.stdout)


class RetroTests(SameFaceBook):
    def test_a_face_complaint_on_two_dates_is_recurring(self):
        done = run(RETRO, "timeline", self.book, "--no-audit")
        self.assertEqual(done.returncode, 0, done.stderr)
        signals = {(s["kind"], s["note"].split(" on ")[0]): s for s in json.loads(done.stdout)["signals"]}
        recurring = signals[("recurring_complaint", "owner comments about faces")]
        self.assertEqual(recurring["count"], 2)
        self.assertIn("2026-12-10, 2026-12-19", recurring["note"])
        self.assertEqual(signals[("comment_themes", "1 owner comment(s) about hands")]["count"], 1)


class ReceiptSessionTests(unittest.TestCase):
    def test_record_attempt_writes_the_generator_session(self):
        import test_world_and_generation as wg  # noqa: PLC0415

        case = wg.WorldAndGenerationTests("test_record_attempt_stores_an_external_image")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        case.root = Path(temporary.name).resolve()
        case.book()
        self.assertEqual(case.cli("story-render", "compose_prompt.py", "S02").returncode, 0)
        image = case.write("out.png", wg.png())
        env = {"PATH": "/usr/bin:/bin", "STORYBOOK_SESSION": "gen-env-1"}
        done = run(RECORD, case.root, "s02", "--image", image, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        receipt = json.loads((case.root / json.loads(done.stdout)["receipt"]).read_text())
        self.assertEqual(receipt["generator_session"], "gen-env-1")
        done = run(RECORD, case.root, "s02", "--begin", "--new-candidate", "--session", "gen-flag-2")
        self.assertEqual(done.returncode, 0, done.stderr)
        receipt = json.loads((case.root / json.loads(done.stdout)["receipt"]).read_text())
        self.assertEqual(receipt["generator_session"], "gen-flag-2")


if __name__ == "__main__":
    unittest.main()
