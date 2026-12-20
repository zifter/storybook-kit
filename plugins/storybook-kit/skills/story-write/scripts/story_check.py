#!/usr/bin/env python3
"""Check a story against its brief and the story rules.

Subcommands (all print JSON; the exit code is 1 when the check fails):

  brief <book|brief.md>          required brief fields answered and confirmed
  target --minutes 5-7 --language en ru
                                  read-aloud minutes -> word range per language
  stats <manuscript.md> --language en [--age 6]
                                  words, read-aloud minutes, sentences, dialogue, refrains
  outline <book>                 beat sheet: scenes, pages, visible actions, word budget
  report <book>                  scored rules checklist for the current manuscript
  translation <book> --language ru
                                  translation word count, scenes, names and rhythm
  setting <book|setting.md>      setting research: sections, sources, 'Not here'
  status <book>                  the story stage reached and the next step
"""

import sys

# Python version guard: stop with a clear message instead of a traceback.
if sys.version_info < (3, 11):
    sys.exit(
        f"{__file__.replace(chr(92), '/').rsplit('/', 1)[-1]}: Storybook Kit needs Python 3.11 or newer; "
        f"this is Python {sys.version.split()[0]} ({sys.executable}). Run it with a newer python3, "
        "for example /opt/homebrew/bin/python3 or 'uv run --python 3.11 python <script>'."
    )

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath

import story_text as st

SKILLS = Path(__file__).resolve().parents[2]

VERSIONED = re.compile(r"^v(\d+)\.md$")


class CheckError(Exception):
    pass


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CheckError(f"{path} does not exist") from None
    except ValueError as error:
        raise CheckError(f"{path} is not valid JSON: {error}") from None


def inside(root, relative):
    path = PurePosixPath(relative) if isinstance(relative, str) else None
    if path is None or not relative or path.is_absolute() or ".." in path.parts or "\\" in relative:
        raise CheckError(f"path {relative!r} must be relative to the book and stay inside it")
    return root / path


def rel(root, path):
    return path.relative_to(root).as_posix()


def latest(root, folder, prefix=""):
    pattern = re.compile(rf"^{re.escape(prefix)}v(\d+)\.md$")
    found = []
    if (root / folder).is_dir():
        for path in (root / folder).iterdir():
            if match := pattern.match(path.name):
                found.append((int(match[1]), path))
    return max(found)[1] if found else None


class Book:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.project = read_json(self.root / "project.json")
        if not isinstance(self.project, dict):
            raise CheckError("project.json must be an object")
        self.artifacts = self.project.get("artifacts") or {}

    def artifact(self, key, folder, prefix=""):
        if isinstance(self.artifacts.get(key), str):
            path = inside(self.root, self.artifacts[key])
            if not path.is_file():
                raise CheckError(f"artifacts.{key} {self.artifacts[key]!r} does not exist")
            return path
        return latest(self.root, folder, prefix)

    def stale_pointer(self, key, folder, prefix=""):
        """A problem when artifacts.<key> points at an older vNN than the newest file."""
        pointer = self.artifacts.get(key)
        newest = latest(self.root, folder, prefix)
        if not isinstance(pointer, str) or newest is None:
            return None
        current = inside(self.root, pointer)
        if current.parent == newest.parent and current != newest and re.match(
                rf"^{re.escape(prefix)}v\d+\.md$", current.name) and current.name < newest.name:
            return (f"artifacts.{key} points at {pointer}, but {rel(self.root, newest)} is newer: check that "
                    f"file directly, then move the pointer")
        return None

    def brief(self, wpm=None):
        path = self.artifact("brief", "brief")
        if path is None:
            return None, None
        return path, st.parse_brief(path.read_text(encoding="utf-8"), wpm)

    def outline(self):
        path = self.artifact("outline", "plan", "outline-")
        if path is None:
            return None, None
        return path, st.parse_outline(path.read_text(encoding="utf-8"))

    def setting(self):
        return self.artifact("setting", "references", "setting-")

    def register_names(self):
        """Character names and aliases from characters/index.json, if it exists."""
        pointer = self.artifacts.get("characters")
        path = inside(self.root, pointer) if isinstance(pointer, str) else self.root / "characters/index.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        names = []
        for character in data.get("characters", []) if isinstance(data, dict) else []:
            if isinstance(character, dict):
                for name in [character.get("name")] + list(character.get("aliases") or []):
                    if isinstance(name, str) and name.strip():
                        names.append(name.strip())
        return names

    def age(self, brief):
        return self.age_source(brief)["value"]

    def age_source(self, brief):
        """The age R03 uses and where it came from: the brief's youngest reader, else the
        lower bound of the catalog age, else none (the youngest band). Disagreements
        between the brief and the catalog are listed."""
        catalog = re.match(r"(\d+)", str(self.project.get("age", "")))
        shelf = int(catalog[1]) if catalog else None
        conflicts = []
        if brief and brief["reader_age"] is not None:
            if shelf is not None and shelf != brief["reader_age"]:
                conflicts.append(f"the catalog age {self.project.get('age')!r} starts at {shelf}, the brief's "
                                 f"youngest reader is {brief['reader_age']}; R03 uses the brief")
            return {"value": brief["reader_age"], "source": "brief Reader (youngest reader)",
                    "conflicts": conflicts}
        if shelf is not None:
            return {"value": shelf, "source": f"catalog age {self.project.get('age')!r} (lower bound)",
                    "conflicts": ["no reader age in the brief: confirm the youngest reader with the owner"]}
        return {"value": None, "source": "none: the youngest sentence band is used", "conflicts": []}

    def translation(self, language):
        for entry in self.project.get("translations") or []:
            if isinstance(entry, dict) and entry.get("language") == language:
                return entry
        raise CheckError(f"project.json has no translation with language {language!r}")


def target_for(brief, language, wpm=None):
    if not brief or not brief["read_aloud_minutes"]:
        return None
    pace = st.wpm_for(language, wpm, brief.get("paces"))
    kind = brief.get("read_aloud_kind") or "range"
    words = st.target_words(brief["read_aloud_minutes"], pace, kind)
    return {"wpm": pace, "minutes": brief["read_aloud_minutes"], "minutes_kind": kind, "words": words,
            "limit": st.length_band(words, kind=kind)}


def length_status(count, target):
    """(R02 status, R25 status, note) for a word count against the target."""
    low, high = target["words"]
    limit_low, limit_high = target["limit"]
    minutes = target["minutes"]
    if target.get("minutes_kind") == "ceiling":
        note = f"{count} words, target {low}-{high} (up to {minutes[1]:g} min at {target['wpm']} wpm)"
    else:
        note = f"{count} words, target {low}-{high} ({minutes[0]:g}-{minutes[1]:g} min at {target['wpm']} wpm)"
    difference = st.length_note(count, target["words"], target["wpm"])
    if difference:
        note += f"; {difference}"
    inside_limit = limit_low <= count <= limit_high
    if difference and target.get("minutes_kind") == "ceiling":
        note += ", within the ceiling" if inside_limit else ", over the owner's ceiling"
    elif difference:
        note += (f", within the {st.LENGTH_TOLERANCE:.0%} margin ({limit_low}-{limit_high})" if inside_limit
                 else f", beyond the {st.LENGTH_TOLERANCE:.0%} margin ({limit_low}-{limit_high})")
    return ("pass" if inside_limit else "fail"), ("pass" if not difference else "fail"), note


def names_note(report, names):
    variants = [f"{v['scene']}: {v['found']} (expected {v['expected']})" for v in report["variants"]]
    unlisted = [f"{u['name']} ({', '.join(u['scenes'])})" for u in report["unlisted"]]
    parts = list(variants)
    if unlisted:
        parts.append("not in the brief's Names: " + ", ".join(unlisted))
    if not parts:
        parts.append(f"{len(names)} name(s) consistent")
    possible = [f"{v['scene']}: {v['found']}" for v in report["possible_variants"]]
    if possible:
        parts.append("sentence-initial word(s) like a name, not counted: " + ", ".join(possible))
    return "; ".join(parts)


def check_name(path):
    """manuscript/v02.md -> manuscript-v02, manuscript/v02.ru.md -> manuscript-v02.ru"""
    return "manuscript-" + path.name[: -len(".md")] if path.name.endswith(".md") else path.stem


# Rules report --------------------------------------------------------------


def auto_rules(data, brief, target, outline, language, register=()):
    results = {}
    if target is None:
        results["R02"] = results["R25"] = ("unscored", "no confirmed brief with a read-aloud time")
    else:
        limit, exact, note = length_status(data["words"], target)
        results["R02"] = (limit, note)
        results["R25"] = (exact, note)
    limits = data["sentence_limits"]
    results["R03"] = (
        "pass" if st.sentences_ok(data) else "fail",
        f"average {data['average_sentence_words']} (limit {limits['average']}), longest "
        f"{data['longest_sentence_words']}, {data['sentences_over_maximum']} over {limits['maximum']}",
    )
    results["R10"] = ("pass" if data["dialogue_paragraphs"] else "fail",
                      f"{data['dialogue_paragraphs']} dialogue paragraph(s)")
    repeated = data["refrains"][:3] + [f"call: {call}" for call in data["calls"][:3]]
    results["R11"] = ("pass" if repeated else "fail", "; ".join(repeated) or "no repeated phrase or call")
    bad = [s["id"] or "(no scene heading)" for s in data["scenes"] if not s["id"] or not s["image"]]
    structure = data.get("_structure", [])
    results["R19"] = ("pass" if data["scenes"] and not bad and not structure else "fail",
                      f"{len(data['scenes'])} scene(s)" + (f"; missing: {', '.join(bad)}" if bad else "")
                      + ("; " + "; ".join(structure) if structure else ""))
    if brief is None:
        results["R21"] = ("unscored", "no brief with Names")
    else:
        names = [entry["name"] for entry in brief["names"]]
        names += [name for name in register if name not in names]
        fields = brief["fields"]
        known = [fields.get(key, "") for key in ("Real places", "Setting", "Companions", "Cast", "Real people")]
        report = st.name_report(data["_scenes"], names, language, known)
        absent = [name for name, where in report["scenes"].items() if not where]
        note = names_note(report, names)
        brief_names = [entry["name"] for entry in brief["names"]]
        absent = [name for name in absent if name in brief_names]
        if absent:
            note += f"; in the brief's Names but not in the text: {', '.join(absent)} (renamed, or remove it " \
                    "from a new brief version)"
        results["R21"] = ("fail" if report["variants"] or report["unlisted"] or absent else "pass", note)
    if outline is not None:
        written = {s["id"]: s["words"] for s in data["scenes"]}
        off = []
        for row in outline["rows"]:
            words = written.get(row["scene"])
            if words is None:
                off.append(f"{row['scene']} missing")
            elif not row["words"] * 0.5 <= words <= row["words"] * 1.5:
                off.append(f"{row['scene']} {words}/{row['words']}")
        results["R23"] = ("fail" if off or outline["problems"] else "pass",
                          "; ".join(off + outline["problems"]) or f"{len(outline['rows'])} scene(s) within budget")
    if not data.get("segmented", True):
        # Word and sentence counts are not reliable without spaces between words: these
        # rules take the reviewer's verdict from a timed reading instead.
        for key in st.UNSEGMENTED_RULES:
            results[key] = ("manual", f"{language} is written without spaces between words: give a verdict "
                                      "from a timed reading aloud (the automatic count is not used)")
    return results


def report(book, manuscript=None, review=None, wpm=None):
    root = book.root
    if manuscript is None:
        pointer = book.artifacts.get("manuscript")
        if not isinstance(pointer, str):
            raise CheckError("project.json has no artifacts.manuscript")
        manuscript = pointer
    path = inside(root, manuscript)
    if not path.is_file():
        raise CheckError(f"manuscript {manuscript!r} does not exist")
    brief_path, brief = book.brief(wpm)
    outline_path, outline = book.outline()
    language = book.project.get("language") or (brief["languages"][0] if brief and brief["languages"] else None)
    text = path.read_text(encoding="utf-8")
    data = st.stats(text, language, book.age(brief), wpm)
    data["_scenes"] = st.parse_manuscript(text)["scenes"]
    data["_structure"] = st.manuscript_problems(text)
    target = target_for(brief, language, wpm)
    if target:
        data["target_words"] = target["words"]
        data["target_minutes"] = target["minutes"]
    if outline:
        budget = {row["scene"]: row["words"] for row in outline["rows"]}
        for scene in data["scenes"]:
            scene["budget"] = budget.get(scene["id"])
    applies = set(brief["applies"]) if brief else {"always"}
    if outline is not None:
        applies.add("outline")
    review_path = inside(root, review) if review else root / "checks" / f"{check_name(path)}.review.json"
    verdicts, review_note, review_problems, reviewed = {}, None, [], {}
    if review_path.is_file():
        reviewed = read_json(review_path)
        if not isinstance(reviewed, dict):
            review_problems.append("the review must be a JSON object")
            reviewed = {}
        if not isinstance(reviewed.get("manuscript"), str):
            review_note = "the review names no manuscript"
            review_problems.append(f"manuscript: name the reviewed text, \"{rel(root, path)}\"")
        elif reviewed["manuscript"] != rel(root, path):
            review_note = f"review is for {reviewed.get('manuscript')}, not {rel(root, path)}"
            review_problems.append(review_note)
        else:
            verdicts = reviewed.get("verdicts") or {}
            if not isinstance(verdicts, dict):
                review_problems.append("verdicts must be an object keyed by rule ID")
                verdicts = {}
        if review_note:
            reviewed = {}
    else:
        review_note = f"no review file {rel(root, review_path) if review_path.is_relative_to(root) else review_path}"
    automatic = auto_rules(data, brief, target, outline, language, book.register_names())
    all_rules = st.load_rules()
    ids = {rule["id"]: rule for rule in all_rules}
    for key, verdict in verdicts.items():
        if key not in ids:
            review_problems.append(f"verdicts.{key}: no such rule")
        elif not isinstance(verdict, dict) or not isinstance(verdict.get("pass"), bool):
            review_problems.append(f"verdicts.{key}: expected {{\"pass\": true|false, \"note\": \"...\"}}")
        elif not str(verdict.get("note", "")).strip():
            review_problems.append(f"verdicts.{key}: a verdict needs a note that names the scene")
    overrides = {}
    requested = reviewed.get("overrides") or {}
    if not isinstance(requested, dict):
        review_problems.append("overrides must be an object keyed by rule ID")
        requested = {}
    for key, override in requested.items():
        rule = ids.get(key)
        if rule is None or rule["check"] != "auto":
            review_problems.append(f"overrides.{key}: only an auto rule can be overridden by the owner")
        elif not isinstance(override, dict) or not str(override.get("note", "")).strip() \
                or not str(override.get("by", "")).strip():
            review_problems.append(f"overrides.{key}: expected {{\"by\": \"owner\", \"note\": \"what the owner said\"}}")
        else:
            overrides[key] = override
    profile = brief.get("profile", st.DEFAULT_PROFILE) if brief else st.DEFAULT_PROFILE
    profiles = st.load_profiles()
    advisory = set(profiles.get(profile, {}).get("advisory", []))
    if brief and brief.get("text_mode") == "supplied":
        advisory |= set(profiles.get("supplied", {}).get("advisory", []))
        profile = f"{profile}, supplied text"
    rules = []
    for rule in all_rules:
        entry = {key: rule[key] for key in ("id", "key", "title", "check", "severity")}
        measured = automatic.get(rule["id"], ("unscored", "not measured"))
        if rule["applies"] not in applies:
            entry.update(status="n/a", note=f"applies to {rule['applies']} stories")
        elif rule["check"] == "auto" and measured[0] == "manual":
            verdict = verdicts.get(rule["id"])
            if isinstance(verdict, dict) and isinstance(verdict.get("pass"), bool) \
                    and str(verdict.get("note", "")).strip():
                entry.update(status="pass" if verdict["pass"] else "fail",
                             note=f"timed reading: {verdict['note']}")
            else:
                entry.update(status="unscored", note=measured[1])
        elif rule["check"] == "auto":
            entry["status"], entry["note"] = measured
            override = overrides.get(rule["id"])
            if override and entry["status"] == "fail":
                entry.update(status="override", note=f"{entry['note']}; overridden by {override['by']}: "
                                                     f"{override['note']}")
        else:
            verdict = verdicts.get(rule["id"])
            if isinstance(verdict, dict) and isinstance(verdict.get("pass"), bool) \
                    and str(verdict.get("note", "")).strip():
                entry.update(status="pass" if verdict["pass"] else "fail", note=str(verdict["note"]))
            elif verdict is not None and review_note is None:
                entry.update(status="unscored", note="malformed verdict: see review_problems")
            else:
                entry.update(status="unscored", note=review_note or "no verdict in the review")
        if rule["id"] in advisory and entry["status"] != "n/a":
            entry["advisory"] = True
            entry["note"] = f"advisory for the {profile} profile: {entry['note']}"
        rules.append(entry)
    applicable = [r for r in rules if r["status"] != "n/a"]
    passed = [r["id"] for r in applicable if r["status"] == "pass"]
    overridden = [r["id"] for r in applicable if r["status"] == "override"]
    failing = ("pass", "override")
    gates = [r for r in applicable if not r.get("advisory")]
    must_failed = [r["id"] for r in gates if r["severity"] == "must" and r["status"] not in failing]
    should_failed = [r["id"] for r in gates if r["severity"] == "should" and r["status"] not in failing]
    advisory_failed = [r["id"] for r in applicable if r.get("advisory") and r["status"] not in failing]
    data.pop("_scenes")
    data.pop("_structure")
    prerequisites = readiness(book, brief, brief_path, outline, outline_path, data)
    return {
        "schema_version": 1,
        "manuscript": rel(root, path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "text_sha256": st.words_digest(text),
        "language": language,
        "brief": rel(root, brief_path) if brief_path else None,
        "brief_ok": brief["ok"] if brief else False,
        "outline": rel(root, outline_path) if outline_path else None,
        "review": rel(root, review_path) if review_path.is_file() and review_path.is_relative_to(root) else None,
        "applies": sorted(applies),
        "profile": profile,
        "age": book.age_source(brief),
        "stats": data,
        "rules": rules,
        "review_problems": review_problems,
        "prerequisites": prerequisites,
        "inputs": inputs_of(root, path, brief_path, outline_path, book.setting(),
                            book.artifact("concepts", "plan", "concepts-"),
                            review_path if review_path.is_file() else None),
        "score": {
            "passed": len(passed),
            "applicable": len(applicable),
            "must_failed": must_failed,
            "should_failed": should_failed,
            "overridden": overridden,
            "advisory_failed": advisory_failed,
        },
        "ok": not must_failed and not prerequisites,
    }


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs_of(root, manuscript, brief, outline, setting, concepts, review):
    """The files a report was made from, with their hashes, so a later change to any
    of them makes the report stale for the approval and the audit."""
    found = {"manuscript": manuscript, "brief": brief, "outline": outline, "setting": setting,
             "concepts": concepts, "review": review, "rules": st.RULES}
    return {key: {"path": rel(root, path) if path.is_relative_to(root) else "story-rules.json",
                  "sha256": file_digest(path)}
            for key, path in found.items() if path is not None and path.is_file()}


def readiness(book, brief, brief_path, outline, outline_path, data):
    """What a new story needs before the owner sees it, beside the rule score."""
    problems = []
    if brief is None:
        return ["no brief: confirm one with story-brief first"]
    if not brief["ok"]:
        problems.append(f"brief {rel(book.root, brief_path)} is not confirmed: " + "; ".join(brief["problems"][:3]))
    stale = book.stale_pointer("brief", "brief")
    if stale:
        problems.append(stale)
    if brief.get("text_mode") == "supplied":
        return problems
    adapted = brief.get("text_mode") == "adapted"
    if "real-place" in brief["applies"]:
        found = book.setting()
        if found is None:
            problems.append("the brief names a real place, but there is no setting research")
        else:
            checked = st.parse_setting(found.read_text(encoding="utf-8"))
            problems += [f"{rel(book.root, found)}: {p}" for p in checked["problems"]]
    concepts = book.artifact("concepts", "plan", "concepts-")
    if adapted:
        # The owner's text is the concept; an outline is checked when there is one.
        concepts = True
    if concepts is True:
        pass
    elif concepts is None:
        problems.append("no concepts: the owner chooses a concept in story-plan")
    elif not (st.section(concepts.read_text(encoding="utf-8"), "Choice") or "").strip():
        problems.append(f"{rel(book.root, concepts)} records no ## Choice")
    if outline is None:
        if not adapted:
            problems.append("no outline (plan/outline-vNN.md)")
    else:
        problems += [f"{rel(book.root, outline_path)}: {p}" for p in outline["problems"]]
        stale = book.stale_pointer("outline", "plan", "outline-")
        if stale:
            problems.append(stale)
        planned = [row["scene"] for row in outline["rows"]]
        written = [scene["id"] for scene in data["scenes"]]
        if planned != written:
            problems.append(f"scenes {' '.join(written)} differ from the outline's {' '.join(planned)}")
    return problems


def report_markdown(data):
    stats = data["stats"]
    target = stats.get("target_words")
    lines = [
        f"# Story check: {data['manuscript']}",
        "",
        f"- Score: {data['score']['passed']}/{data['score']['applicable']} rules passed; "
        f"must failed: {', '.join(data['score']['must_failed']) or 'none'}; "
        f"should failed: {', '.join(data['score']['should_failed']) or 'none'}"
        + (f"; owner overrides: {', '.join(data['score']['overridden'])}" if data["score"]["overridden"] else ""),
        f"- Words: {stats['words']}" + (f" (target {target[0]}-{target[1]})" if target else ""),
        f"- Read-aloud: about {stats['minutes']:g} min at {stats['wpm']} words per minute",
        f"- Reader age for sentence length: {data['age']['value'] if data['age']['value'] is not None else 'none'}"
        f" ({data['age']['source']})" + "".join(f"; {c}" for c in data["age"]["conflicts"]),
        f"- Profile: {data['profile']}"
        + (f"; advisory rules failing: {', '.join(data['score']['advisory_failed'])}"
           if data["score"]["advisory_failed"] else ""),
        f"- Sentences: {stats['sentences']}, average {stats['average_sentence_words']} words, "
        f"longest {stats['longest_sentence_words']}",
        f"- Result: {'ready to show for approval' if data['ok'] else 'revise before approval'}",
    ]
    if data["review_problems"]:
        lines += ["- Review file problems: " + "; ".join(data["review_problems"])]
    if data["prerequisites"]:
        lines += ["- Not ready: " + "; ".join(data["prerequisites"])]
    lines += [
        "",
        "| Rule | Severity | Status | Note |",
        "| --- | --- | --- | --- |",
    ]
    for rule in data["rules"]:
        note = rule["note"].replace("|", "\\|")
        lines.append(f"| {rule['id']} {rule['title']} | {rule['severity']} | {rule['status']} | {note} |")
    return "\n".join(lines) + "\n"


# Translation ---------------------------------------------------------------


def translation(book, language, wpm=None):
    root = book.root
    entry = book.translation(language)
    primary_path = inside(root, book.artifacts.get("manuscript", ""))
    path = inside(root, entry.get("manuscript", ""))
    for item in (primary_path, path):
        if not item.is_file():
            raise CheckError(f"manuscript {rel(root, item)!r} does not exist")
    brief_path, brief = book.brief(wpm)
    paces = brief.get("paces") if brief else None
    age = book.age(brief)
    primary_language = book.project.get("language")
    primary_text = primary_path.read_text(encoding="utf-8")
    text = path.read_text(encoding="utf-8")
    source = st.stats(primary_text, primary_language, age, st.wpm_for(primary_language, wpm, paces))
    data = st.stats(text, language, age, st.wpm_for(language, wpm, paces))
    problems, warnings = [], []
    source_ids = [s["id"] for s in source["scenes"]]
    ids = [s["id"] for s in data["scenes"]]
    if ids != source_ids:
        problems.append(f"scenes {' '.join(ids)} differ from the primary scenes {' '.join(source_ids)}")
    target = target_for(brief, language, wpm)
    if target is None:
        warnings.append("no confirmed brief with a read-aloud time: length checked against the primary only")
    else:
        low, high = target["words"]
        limit, exact, _ = length_status(data["words"], target)
        difference = st.length_note(data["words"], target["words"], target["wpm"])
        if limit == "fail":
            problems.append(f"{data['words']} words, target {low}-{high} for {language}: {difference}, "
                            f"beyond the {st.LENGTH_TOLERANCE:.0%} margin")
        elif exact == "fail":
            warnings.append(f"{data['words']} words, target {low}-{high} for {language}: {difference}")
    ratio = data["minutes_exact"] / source["minutes_exact"] if source["minutes_exact"] else 0
    if not 0.8 <= ratio <= 1.25:
        problems.append(f"read-aloud time {data['minutes']:g} min is {ratio:.2f} of the primary "
                        f"{source['minutes']:g} min (allowed 0.80-1.25)")
    by_id = {s["id"]: s for s in source["scenes"]}
    for scene in data["scenes"]:
        original = by_id.get(scene["id"])
        if not original or not original["words"]:
            continue
        mine = scene["words"] / st.wpm_for(language, wpm, paces)
        theirs = original["words"] / st.wpm_for(primary_language, wpm, paces)
        if not 0.67 <= mine / theirs <= 1.5:
            warnings.append(f"{scene['id']}: read-aloud time {mine / theirs:.2f} of the primary")
        if original["image"] and not scene["image"]:
            problems.append(f"{scene['id']}: image description not translated")
        if language != primary_language:
            for field, label in (("image", "image description"), ("heading", "heading")):
                if original[field] and scene[field].strip().lower() == original[field].strip().lower():
                    problems.append(f"{scene['id']}: {label} copied from the primary, not translated")
        if original["words"] and not scene["words"]:
            problems.append(f"{scene['id']}: the scene has no text")
    if not st.sentences_ok(data):
        problems.append(
            f"sentences: average {data['average_sentence_words']} (limit {data['sentence_limits']['average']}), "
            f"{data['sentences_over_maximum']} over {data['sentence_limits']['maximum']} words"
        )
    if source["dialogue_paragraphs"] and not data["dialogue_paragraphs"]:
        problems.append("the primary has dialogue, the translation has none")
    if source["refrains"] and not data["refrains"]:
        warnings.append("the primary has a refrain, the translation repeats no phrase: keep the repetition")
    names = []
    if brief:
        primary_scenes = st.parse_manuscript(primary_text)["scenes"]
        scenes = st.parse_manuscript(text)["scenes"]
        canonical = [n["name"] for n in brief["names"]]
        found_primary = st.name_report(primary_scenes, canonical, primary_language)["scenes"]
        forms = [n.get(language) for n in brief["names"]]
        found = st.name_report(scenes, [f for f in forms if f], language)
        for entry_name, form in zip(brief["names"], forms):
            name = entry_name["name"]
            if not form:
                if found_primary[name]:
                    problems.append(f"Names: no {language} form for {name} in the brief (write "
                                    f"'{name} ({language}: {name})' when it stays the same)")
                continue
            want, have = found_primary[name], found["scenes"].get(form, [])
            names.append({"name": name, "form": form, "primary_scenes": want, "scenes": have})
            if set(want) != set(have):
                problems.append(f"{name} -> {form}: in primary scenes {' '.join(want) or '-'}, "
                                f"translation scenes {' '.join(have) or '-'}")
        for variant in found["variants"]:
            problems.append(f"{variant['scene']}: {variant['found']} looks like {variant['expected']}")
        for variant in found["possible_variants"]:
            warnings.append(f"{variant['scene']}: {variant['found']} opens a sentence and looks like "
                            f"{variant['expected']}; check it is an ordinary word")
        known = [brief["fields"].get(key, "") for key in ("Real places", "Setting", "Companions", "Cast")]
        listed = [f for f in forms if f] + [n["name"] for n in brief["names"]]
        others = st.name_report(scenes, listed, language, known)["unlisted"]
        for item in others:
            warnings.append(f"{item['name']} ({', '.join(item['scenes'])}) is not in the brief's Names: "
                            f"add it with its {language} form")
    else:
        warnings.append("no brief: names not checked")
    review_problems, review_path = translation_review(root, path, language)
    problems += review_problems
    structure = st.manuscript_problems(text)
    problems += [f"structure: {item}" for item in structure]
    return {
        "schema_version": 1,
        "language": language,
        "review": rel(root, review_path) if review_path.is_file() else None,
        "manuscript": rel(root, path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "text_sha256": st.words_digest(text),
        "primary": {"language": primary_language, "manuscript": rel(root, primary_path),
                    "words": source["words"], "minutes": source["minutes"],
                    "text_sha256": st.words_digest(primary_text)},
        "brief": rel(root, brief_path) if brief_path else None,
        "words": data["words"],
        "minutes": data["minutes"],
        "wpm": data["wpm"],
        "target_words": target["words"] if target else None,
        "minutes_ratio": round(ratio, 2),
        "stats": data,
        "names": names,
        "problems": problems,
        "warnings": warnings,
        "ok": not problems,
    }


TRANSLATION_REVIEW = ("meaning", "facts", "names", "boundaries", "rhythm", "landing")


def translation_review(root, path, language):
    """The bilingual review a count cannot replace: checks/manuscript-vNN.<lang>.review.json
    with a verdict and note for meaning, facts, names, boundaries, rhythm and landing."""
    review_path = root / "checks" / f"{check_name(path)}.review.json"
    if not review_path.is_file():
        return [f"no bilingual review {rel(root, review_path)} (verdicts for {', '.join(TRANSLATION_REVIEW)})"], \
            review_path
    reviewed = read_json(review_path)
    problems = []
    if not isinstance(reviewed, dict) or reviewed.get("manuscript") != rel(root, path):
        return [f"{rel(root, review_path)} is not a review of {rel(root, path)}"], review_path
    verdicts = reviewed.get("verdicts") if isinstance(reviewed.get("verdicts"), dict) else {}
    for key in TRANSLATION_REVIEW:
        verdict = verdicts.get(key)
        if not isinstance(verdict, dict) or not isinstance(verdict.get("pass"), bool) \
                or not str(verdict.get("note", "")).strip():
            problems.append(f"review: no verdict with a note for {key}")
        elif not verdict["pass"]:
            problems.append(f"review: {key} failed: {verdict['note']}")
    return problems, review_path


def translation_markdown(data):
    lines = [
        f"# Translation check: {data['manuscript']} ({data['language']})",
        "",
        f"- Words: {data['words']}" + (f" (target {data['target_words'][0]}-{data['target_words'][1]})"
                                       if data["target_words"] else ""),
        f"- Read-aloud: about {data['minutes']:g} min, {data['minutes_ratio']:.2f} of the primary "
        f"({data['primary']['minutes']:g} min)",
        f"- Result: {'consistent' if data['ok'] else 'revise'}",
        "",
    ]
    lines += ["## Problems", ""] + [f"- {p}" for p in data["problems"] or ["none"]] + [""]
    lines += ["## Warnings", ""] + [f"- {w}" for w in data["warnings"] or ["none"]]
    return "\n".join(lines) + "\n"


def write_once(root, name, data, markdown):
    """Write checks/<name>.json and .md. An existing report is replaced only when it was
    made for the same manuscript bytes (a verdict changed, not the text)."""
    folder = root / "checks"
    targets = [folder / f"{name}.json", folder / f"{name}.md"]
    if any(target.exists() for target in targets):
        try:
            previous = json.loads(targets[0].read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = None
        if not isinstance(previous, dict) or (previous.get("sha256") != data["sha256"] and previous.get("ok")):
            raise CheckError(f"{rel(root, targets[0])} exists for another text and is never overwritten; "
                             "check a new manuscript version instead")
        data["replaced"] = True
    folder.mkdir(exist_ok=True)
    targets[0].write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    targets[1].write_text(markdown, encoding="utf-8")
    return [rel(root, target) for target in targets]


# Setting and status --------------------------------------------------------


def setting(book_or_file):
    path = Path(book_or_file)
    if path.is_dir():
        book = Book(path)
        found = book.setting()
        if found is None:
            raise CheckError(f"{path} has no setting research (artifacts.setting or references/setting-vNN.md)")
        path = found
    elif not path.is_file():
        raise CheckError(f"{path} does not exist")
    return {"setting": str(path), **st.parse_setting(path.read_text(encoding="utf-8"))}


def stage(name, status, detail, skill):
    return {"stage": name, "status": status, "detail": detail, "skill": skill}


def status(book, wpm=None):
    """Which story and illustration stages a book has reached, and the next step."""
    sys.path.insert(0, str(SKILLS / "story-review/scripts"))
    sys.path.insert(0, str(SKILLS / "story-approve/scripts"))
    import approval  # noqa: PLC0415

    root, project, artifacts = book.root, book.project, book.artifacts
    stages = []
    brief_pointer = artifacts.get("brief")
    legacy = (isinstance(brief_pointer, str) and not brief_pointer.startswith("brief/")) or (
        brief_pointer is None and not (root / "brief").is_dir()
        and (isinstance(artifacts.get("manuscript"), str) or (root / "renders").is_dir())
    )
    try:
        brief_path, brief = book.brief(wpm)
    except CheckError as error:
        brief_path, brief = None, None
        stages.append(stage("brief", "missing", str(error), "story-brief"))
    if brief_path is not None and not brief_path.as_posix().split("/")[-2] == "brief":
        brief = None
    if not stages:
        if brief is None:
            stages.append(stage("brief", "missing", "no brief/vNN.md" + (
                f" (artifacts.brief is {brief_pointer!r}, a pre-0.8.0 note)" if legacy else ""), "story-brief"))
        elif not brief["ok"]:
            stages.append(stage("brief", "open", "; ".join(brief["problems"][:3]), "story-brief"))
        else:
            stages.append(stage("brief", "done", rel(root, brief_path), "story-brief"))
    manuscript = artifacts.get("manuscript")
    has_text = isinstance(manuscript, str) and (root / manuscript).is_file()
    if brief and "real-place" in brief["applies"]:
        found = book.setting()
        stages.append(stage("research", "done" if found else "missing",
                            rel(root, found) if found else "Real places names a place", "story-research"))
    elif brief:
        stages.append(stage("research", "n/a", "no real place in the brief", "story-research"))
    _, outline = book.outline()
    concepts = book.artifact("concepts", "plan", "concepts-")
    if outline is not None and concepts is not None:
        stages.append(stage("plan", "done", "concepts and outline", "story-plan"))
    elif has_text and (legacy or outline is None):
        stages.append(stage("plan", "skipped", "a manuscript exists; plan again only when the text changes",
                            "story-plan"))
    else:
        stages.append(stage("plan", "missing", "concepts" if concepts is None else "outline", "story-plan"))
    if not has_text:
        stages.append(stage("write", "missing", "no artifacts.manuscript", "story-write"))
    else:
        path = root / manuscript
        report_path = root / "checks" / f"{check_name(path)}.json"
        try:
            previous = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = None
        if not isinstance(previous, dict) or previous.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest():
            stages.append(stage("write", "unchecked", f"no check report for {manuscript}: run report --write",
                                "story-write"))
        elif not previous.get("ok"):
            stages.append(stage("write", "failing", "must failed: " + ", ".join(
                previous.get("score", {}).get("must_failed", [])), "story-write"))
        else:
            stages.append(stage("write", "done", rel(root, report_path), "story-write"))
    texts = approval.states(root, project)
    primary = texts[0] if texts else {"status": "missing"}
    stages.append(stage("approve", "done" if primary["status"] == "approved" else primary["status"],
                        primary.get("problem") or primary.get("manuscript") or "", "story-approve"))
    wanted = brief["languages"][1:] if brief else []
    listed = {t["language"]: t for t in texts[1:]}
    missing = [language for language in wanted if language not in listed]
    pending = [f"{t['language']}: {t['status']}" for t in texts[1:] if t["status"] != "approved"]
    if not wanted and not listed:
        stages.append(stage("translate", "n/a", "one language", "story-translate"))
    elif missing or pending:
        stages.append(stage("translate", "open", "; ".join([f"{m}: no translation" for m in missing] + pending),
                            "story-translate"))
    else:
        stages.append(stage("translate", "done", ", ".join(listed), "story-translate"))
    board = artifacts.get("artbook_board")
    cast = approval.cast_state(root, project) if board else {"status": "missing", "problem": None}
    if not board:
        detail = "no art-book board: turnaround sheets and a height line-up, approved before scenes"
    else:
        detail = cast.get("problem") or "record it with approval.py record --cast"
    stages.append(stage("cast", "done" if cast["status"] == "approved" else cast["status"],
                        board if cast["status"] == "approved" else detail, "story-artbook"))
    renders = sorted((root / "renders").glob("*/attempts/*.json"))
    stages.append(stage("illustrate", "started" if renders else "not started",
                        f"{len(renders)} render receipt(s)", "story-render"))
    blocking = next((s for s in stages if s["status"] not in ("done", "n/a", "skipped", "started")), None)
    step = f"{blocking['stage']}: {blocking['detail']} ({blocking['skill']})" if blocking else \
        "review: check the renders and build the edition (story-review)"
    if legacy:
        step += "; this book predates the story pipeline: follow the legacy-book route in story-workflow"
    return {"book": project.get("id", root.name), "legacy": legacy, "stages": stages, "next": step,
            "ok": blocking is None}


# CLI -----------------------------------------------------------------------


def positive(value):
    try:
        number = int(value)
    except ValueError:
        number = 0
    if number <= 0:
        raise argparse.ArgumentTypeError("expected a positive whole number")
    return number


def minutes_range(value):
    span = st.parse_minutes(value if "min" in value else value + " min")
    if span is None:
        raise argparse.ArgumentTypeError("expected minutes such as 5 or 5-7")
    return span


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wpm", type=positive, help="read-aloud words per minute for every language "
                        "(before the subcommand: story_check.py --wpm 110 report <book>)")
    sub = parser.add_subparsers(dest="command", required=True)
    brief = sub.add_parser("brief", help="check that the brief is complete and confirmed")
    brief.add_argument("path", type=Path, help="book directory or brief file")
    target = sub.add_parser("target", help="word range for a read-aloud time")
    target.add_argument("--minutes", type=minutes_range, required=True)
    target.add_argument("--language", nargs="+", required=True)
    stats = sub.add_parser("stats", help="measure one manuscript file")
    stats.add_argument("manuscript", type=Path)
    stats.add_argument("--language", required=True)
    stats.add_argument("--age", type=int)
    outline = sub.add_parser("outline", help="check the beat sheet")
    outline.add_argument("book", type=Path)
    rep = sub.add_parser("report", help="scored rules checklist for the manuscript")
    rep.add_argument("book", type=Path)
    rep.add_argument("--manuscript", help="book-relative manuscript (default: artifacts.manuscript)")
    rep.add_argument("--review", help="book-relative verdicts file (default: checks/manuscript-vNN.review.json)")
    rep.add_argument("--write", action="store_true", help="also write checks/manuscript-vNN.json and .md")
    trans = sub.add_parser("translation", help="check a translation against the primary text")
    trans.add_argument("book", type=Path)
    trans.add_argument("--language", required=True)
    trans.add_argument("--write", action="store_true", help="also write checks/manuscript-vNN.<lang>.json and .md")
    sett = sub.add_parser("setting", help="check the setting research of a real place")
    sett.add_argument("path", type=Path, help="book directory or setting file")
    stat = sub.add_parser("status", help="the stage a book has reached and the next step")
    stat.add_argument("book", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "brief":
            path = args.path
            if path.is_dir():
                found, data = Book(path).brief(args.wpm)
                if found is None:
                    raise CheckError(f"{path} has no brief (artifacts.brief or brief/vNN.md)")
                path = found
            elif path.is_file():
                data = st.parse_brief(path.read_text(encoding="utf-8"), args.wpm)
            else:
                raise CheckError(f"{path} does not exist")
            data = {"brief": str(path), **data}
            ok = data["ok"]
        elif args.command == "target":
            data = {
                language: {"wpm": st.wpm_for(language, args.wpm), "minutes": args.minutes,
                           "words": st.target_words(args.minutes, st.wpm_for(language, args.wpm))}
                for language in args.language
            }
            ok = True
        elif args.command == "stats":
            data = st.stats(args.manuscript.read_text(encoding="utf-8"), args.language, args.age, args.wpm)
            ok = True
        elif args.command == "outline":
            book = Book(args.book)
            path, data = book.outline()
            if path is None:
                raise CheckError(f"{args.book} has no outline (artifacts.outline or plan/outline-vNN.md)")
            _, brief = book.brief(args.wpm)
            language = book.project.get("language")
            total = sum(row["words"] for row in data["rows"])
            target = target_for(brief, language, args.wpm)
            if target and not target["limit"][0] <= total <= target["limit"][1]:
                data["problems"].append(f"budget {total} words is outside the target "
                                        f"{target['words'][0]}-{target['words'][1]} by more than "
                                        f"{st.LENGTH_TOLERANCE:.0%} ({target['limit'][0]}-{target['limit'][1]})")
            elif target and not target["words"][0] <= total <= target["words"][1]:
                data.setdefault("warnings", []).append(
                    f"budget {total} words is outside the target {target['words'][0]}-{target['words'][1]}: "
                    + st.length_note(total, target["words"], target["wpm"]))
            data = {"outline": rel(book.root, path), "total_words": total,
                    "target_words": target["words"] if target else None, **data,
                    "ok": not data["problems"]}
            if data.get("cover") is None:
                data.setdefault("warnings", []).append("no Cover row: plan the cover as its own row")
            ok = data["ok"]
        elif args.command == "setting":
            data = setting(args.path)
            ok = data["ok"]
        elif args.command == "status":
            data = status(Book(args.book), args.wpm)
            ok = True
        elif args.command == "report":
            book = Book(args.book)
            data = report(book, args.manuscript, args.review, args.wpm)
            if args.write:
                data["written"] = write_once(book.root, check_name(Path(data["manuscript"])), data,
                                             report_markdown(data))
            ok = data["ok"]
        else:
            book = Book(args.book)
            data = translation(book, args.language, args.wpm)
            if args.write:
                data["written"] = write_once(book.root, check_name(Path(data["manuscript"])), data,
                                             translation_markdown(data))
            ok = data["ok"]
    except (CheckError, OSError) as error:
        parser.exit(1, f"story_check: {error}\n")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    sys.exit(main())
