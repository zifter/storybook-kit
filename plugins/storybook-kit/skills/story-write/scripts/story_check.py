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
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

import story_text as st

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

    def age(self, brief):
        if brief and brief["reader_age"] is not None:
            return brief["reader_age"]
        match = re.match(r"(\d+)", str(self.project.get("age", "")))
        return int(match[1]) if match else None

    def translation(self, language):
        for entry in self.project.get("translations") or []:
            if isinstance(entry, dict) and entry.get("language") == language:
                return entry
        raise CheckError(f"project.json has no translation with language {language!r}")


def target_for(brief, language, wpm=None):
    if not brief or not brief["read_aloud_minutes"]:
        return None
    pace = st.wpm_for(language, wpm)
    return {"wpm": pace, "minutes": brief["read_aloud_minutes"],
            "words": st.target_words(brief["read_aloud_minutes"], pace)}


def check_name(path):
    """manuscript/v02.md -> manuscript-v02, manuscript/v02.ru.md -> manuscript-v02.ru"""
    return "manuscript-" + path.name[: -len(".md")] if path.name.endswith(".md") else path.stem


# Rules report --------------------------------------------------------------


def auto_rules(data, brief, target, outline, language):
    results = {}
    if target is None:
        results["R02"] = ("unscored", "no confirmed brief with a read-aloud time")
    else:
        low, high = target["words"]
        status = "pass" if low <= data["words"] <= high else "fail"
        results["R02"] = (status, f"{data['words']} words, target {low}-{high} "
                                  f"({target['minutes'][0]:g}-{target['minutes'][1]:g} min at {target['wpm']} wpm)")
    limits = data["sentence_limits"]
    results["R03"] = (
        "pass" if st.sentences_ok(data) else "fail",
        f"average {data['average_sentence_words']} (limit {limits['average']}), longest "
        f"{data['longest_sentence_words']}, {data['sentences_over_maximum']} over {limits['maximum']}",
    )
    results["R10"] = ("pass" if data["dialogue_paragraphs"] else "fail",
                      f"{data['dialogue_paragraphs']} dialogue paragraph(s)")
    results["R11"] = ("pass" if data["refrains"] else "fail",
                      "; ".join(data["refrains"][:3]) or "no repeated phrase")
    bad = [s["id"] or "(no scene heading)" for s in data["scenes"] if not s["id"] or not s["image"]]
    results["R19"] = ("pass" if data["scenes"] and not bad else "fail",
                      f"{len(data['scenes'])} scene(s)" + (f"; missing: {', '.join(bad)}" if bad else ""))
    if brief is None:
        results["R21"] = ("unscored", "no brief with Names")
    else:
        names = [entry["name"] for entry in brief["names"]]
        report = st.name_report(data["_scenes"], names, language)
        absent = [name for name, where in report["scenes"].items() if not where]
        variants = [f"{v['scene']}: {v['found']} (expected {v['expected']})" for v in report["variants"]]
        note = "; ".join(variants) or f"{len(names)} name(s) consistent"
        if absent:
            note += f"; not in the text: {', '.join(absent)}"
        results["R21"] = ("fail" if variants else "pass", note)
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
    verdicts, review_note = {}, None
    if review_path.is_file():
        reviewed = read_json(review_path)
        if reviewed.get("manuscript") not in (None, rel(root, path)):
            review_note = f"review is for {reviewed.get('manuscript')}, not {rel(root, path)}"
        else:
            verdicts = reviewed.get("verdicts") or {}
    else:
        review_note = f"no review file {rel(root, review_path) if review_path.is_relative_to(root) else review_path}"
    automatic = auto_rules(data, brief, target, outline, language)
    rules = []
    for rule in st.load_rules():
        entry = {key: rule[key] for key in ("id", "key", "title", "check", "severity")}
        if rule["applies"] not in applies:
            entry.update(status="n/a", note=f"applies to {rule['applies']} stories")
        elif rule["check"] == "auto":
            entry["status"], entry["note"] = automatic.get(rule["id"], ("unscored", "not measured"))
        else:
            verdict = verdicts.get(rule["id"])
            if isinstance(verdict, dict) and isinstance(verdict.get("pass"), bool):
                entry.update(status="pass" if verdict["pass"] else "fail", note=str(verdict.get("note", "")))
            else:
                entry.update(status="unscored", note=review_note or "no verdict in the review")
        rules.append(entry)
    applicable = [r for r in rules if r["status"] != "n/a"]
    passed = [r["id"] for r in applicable if r["status"] == "pass"]
    must_failed = [r["id"] for r in applicable if r["severity"] == "must" and r["status"] != "pass"]
    should_failed = [r["id"] for r in applicable if r["severity"] == "should" and r["status"] != "pass"]
    data.pop("_scenes")
    return {
        "schema_version": 1,
        "manuscript": rel(root, path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "language": language,
        "brief": rel(root, brief_path) if brief_path else None,
        "brief_ok": brief["ok"] if brief else False,
        "outline": rel(root, outline_path) if outline_path else None,
        "review": rel(root, review_path) if review_path.is_file() and review_path.is_relative_to(root) else None,
        "applies": sorted(applies),
        "stats": data,
        "rules": rules,
        "score": {
            "passed": len(passed),
            "applicable": len(applicable),
            "must_failed": must_failed,
            "should_failed": should_failed,
        },
        "ok": not must_failed,
    }


def report_markdown(data):
    stats = data["stats"]
    target = stats.get("target_words")
    lines = [
        f"# Story check: {data['manuscript']}",
        "",
        f"- Score: {data['score']['passed']}/{data['score']['applicable']} rules passed; "
        f"must failed: {', '.join(data['score']['must_failed']) or 'none'}; "
        f"should failed: {', '.join(data['score']['should_failed']) or 'none'}",
        f"- Words: {stats['words']}" + (f" (target {target[0]}-{target[1]})" if target else ""),
        f"- Read-aloud: about {stats['minutes']:g} min at {stats['wpm']} words per minute",
        f"- Sentences: {stats['sentences']}, average {stats['average_sentence_words']} words, "
        f"longest {stats['longest_sentence_words']}",
        f"- Result: {'ready to show for approval' if data['ok'] else 'revise before approval'}",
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
    age = book.age(brief)
    primary_language = book.project.get("language")
    primary_text = primary_path.read_text(encoding="utf-8")
    text = path.read_text(encoding="utf-8")
    source = st.stats(primary_text, primary_language, age, wpm)
    data = st.stats(text, language, age, wpm)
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
        if not low <= data["words"] <= high:
            problems.append(f"{data['words']} words, target {low}-{high} for {language}")
    ratio = data["minutes"] / source["minutes"] if source["minutes"] else 0
    if not 0.8 <= ratio <= 1.25:
        problems.append(f"read-aloud time {data['minutes']:g} min is {ratio:.2f} of the primary "
                        f"{source['minutes']:g} min (allowed 0.80-1.25)")
    by_id = {s["id"]: s for s in source["scenes"]}
    for scene in data["scenes"]:
        original = by_id.get(scene["id"])
        if not original or not original["words"]:
            continue
        mine = scene["words"] / st.wpm_for(language, wpm)
        theirs = original["words"] / st.wpm_for(primary_language, wpm)
        if not 0.67 <= mine / theirs <= 1.5:
            warnings.append(f"{scene['id']}: read-aloud time {mine / theirs:.2f} of the primary")
        if original["image"] and not scene["image"]:
            problems.append(f"{scene['id']}: image description not translated")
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
                    warnings.append(f"Names: no {language} form for {name} in the brief")
                continue
            want, have = found_primary[name], found["scenes"].get(form, [])
            names.append({"name": name, "form": form, "primary_scenes": want, "scenes": have})
            if set(want) != set(have):
                problems.append(f"{name} -> {form}: in primary scenes {' '.join(want) or '-'}, "
                                f"translation scenes {' '.join(have) or '-'}")
        for variant in found["variants"]:
            problems.append(f"{variant['scene']}: {variant['found']} looks like {variant['expected']}")
    else:
        warnings.append("no brief: names not checked")
    return {
        "schema_version": 1,
        "language": language,
        "manuscript": rel(root, path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "primary": {"language": primary_language, "manuscript": rel(root, primary_path),
                    "words": source["words"], "minutes": source["minutes"]},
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
    folder = root / "checks"
    targets = [folder / f"{name}.json", folder / f"{name}.md"]
    for target in targets:
        if target.exists():
            raise CheckError(f"{rel(root, target)} exists and is never overwritten; "
                             "check a new manuscript version instead")
    folder.mkdir(exist_ok=True)
    targets[0].write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    targets[1].write_text(markdown, encoding="utf-8")
    return [rel(root, target) for target in targets]


# CLI -----------------------------------------------------------------------


def minutes_range(value):
    span = st.parse_minutes(value if "min" in value else value + " min")
    if span is None:
        raise argparse.ArgumentTypeError("expected minutes such as 5 or 5-7")
    return span


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wpm", type=int, help="read-aloud words per minute for every language")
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
            if target and not target["words"][0] <= total <= target["words"][1]:
                data["problems"].append(f"budget {total} words is outside the target "
                                        f"{target['words'][0]}-{target['words'][1]}")
            data = {"outline": rel(book.root, path), "total_words": total,
                    "target_words": target["words"] if target else None, **data,
                    "ok": not data["problems"]}
            ok = data["ok"]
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
