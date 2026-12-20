#!/usr/bin/env python3
"""Collect the evidence for a book retrospective, check a retro summary, aggregate retros.

  retro.py timeline <book> [--notes FILE ...] [--no-audit] [--output FILE]
      Read what the Kit stored for one book (versions of the brief, manuscript,
      references, art book and scene specs; art-book boards and reviews; render
      receipts and selections; Studio comments; the audit; sibling books in the same
      library) and print a JSON timeline with per-stage signals. Read-only.

  retro.py check <summary.json> [--book DIR]
      Validate a retro summary (library/<id>/retro/<date>.json): its fields, that
      every evidence path exists in the book (the summary's book folder, or --book)
      and that every proposal file exists in the Kit. Exit 1 on problems.

  retro.py aggregate <library> [--output FILE]
      Validate every library/*/retro/*.json and print totals by stage and by skill.

Python 3.11+, standard library only.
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
import datetime
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

SCHEMA_VERSION = 1
STAGES = (
    "intake",
    "story",
    "references",
    "style",
    "characters",
    "imagegen",
    "audit",
    "translation",
    "other",
)
STATUSES = ("finished", "abandoned", "in-progress")
SKILL = re.compile(r"story-[a-z0-9-]+")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
VERSIONED = re.compile(r"^(?P<prefix>.*?)v(?P<number>\d+)(?P<ext>\.[A-Za-z0-9]+)$")
SKILLS = Path(__file__).resolve().parents[2]
AUDIT = SKILLS / "story-review/scripts/audit_project.py"
AUDIT_VERDICT = re.compile(r"^audit (passed|failed)")
WORD = re.compile(r"[^\W\d_]{4,}")
# Owner comment themes: a theme on two or more dates is a complaint that came back.
THEMES = {
    "faces": re.compile(
        r"\b(?:face|faces|facial|expression|grimace|same face|eyebrow|лиц|выражени|гримас|мимик|одинаков|бров)",
        re.IGNORECASE,
    ),
    "hands": re.compile(r"\b(?:hand|finger|palm|thumb|рук|руч|пальц|ладон)", re.IGNORECASE),
}

# Families of versioned working files: manifest key -> default location.
FAMILIES = {
    "brief": ("intake", "brief/v01.md"),
    "concepts": ("story", "plan/concepts-v01.md"),
    "outline": ("story", "plan/outline-v01.md"),
    "manuscript": ("story", "manuscript/v01.md"),
    "setting": ("references", "references/setting-v01.md"),
    "references": ("references", "references/v01.md"),
    "artbook": ("style", "artbook/v01.md"),
    "artbook_board": ("style", "artbook/board-v01.json"),
}
BOARD_KIND_STAGE = {
    "style": "style",
    "character": "characters",
    "scene": "imagegen",
    "place": "references",
    "location": "references",
    "prop": "references",
}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def rel(root, path):
    return path.relative_to(root).as_posix()


def inside(root, relative):
    if not isinstance(relative, str) or not relative or relative.startswith("/"):
        return None
    path = (root / relative).resolve()
    return path if path.is_relative_to(root) else None


def versions_like(root, pointer):
    """Every vNN (and vNN.<lang>) sibling of a versioned file, oldest first."""
    path = inside(root, pointer)
    match = VERSIONED.match(Path(pointer).name)
    if path is None or not match:
        return {}
    pattern = re.compile(
        "^"
        + re.escape(match["prefix"])
        + r"v(?P<number>\d+)(?:\.(?P<lang>[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*))?"
        + re.escape(match["ext"])
        + "$"
    )
    found = defaultdict(list)
    if path.parent.is_dir():
        for sibling in path.parent.iterdir():
            hit = pattern.match(sibling.name)
            if hit and sibling.is_file():
                found[hit["lang"] or ""].append((int(hit["number"]), rel(root, sibling)))
    return {lang: [p for _, p in sorted(items)] for lang, items in sorted(found.items())}


def style_key(value):
    if isinstance(value, dict):
        style = value.get("id")
        return f"{style}@{value['revision']}" if style and value.get("revision") else style
    return value if isinstance(value, str) else None


def stage_of_artifact(root, artifact, translations):
    text = artifact or ""
    name = Path(text).name
    for lang in translations:
        if f".{lang}." in name:
            return "translation"
    if text.startswith(("brief/", "story.md")):
        return "intake"
    if text.startswith("manuscript/"):
        return "story"
    if text.startswith(("references/", "world/")):
        return "references"
    if text.startswith("characters/"):
        return "characters"
    if text.startswith("artbook/"):
        return "style"
    if text.startswith(("renders/", "scenes/", "illustrations/")):
        return "imagegen"
    if text.startswith("editions/") or text.endswith(".html"):
        return "audit"
    return "other"


def collect_versions(root, project):
    artifacts = project.get("artifacts") or {}
    versions = {}
    for key, (_, default) in FAMILIES.items():
        pointer = artifacts.get(key) if isinstance(artifacts.get(key), str) else default
        found = versions_like(root, pointer)
        if not found and pointer != default:
            found = versions_like(root, default)
        if not found and isinstance(artifacts.get(key), str):
            # An unversioned current file (references/index.md) is still a stage artifact.
            current = inside(root, artifacts[key])
            if current is not None and current.is_file():
                found = {"": [rel(root, current)]}
        if found:
            versions[key] = found
    specs = {}
    for folder in sorted((root / "scenes").glob("*")):
        found = versions_like(root, f"scenes/{folder.name}/spec-v01.md")
        if found:
            specs[folder.name] = found
    if specs:
        versions["scene_specs"] = specs
    return versions


def collect_styles(root):
    boards, reviews = [], []
    for path in sorted((root / "artbook").glob("board-*.json")):
        data = read_json(path) or {}
        kinds = {
            item.get("id"): item.get("kind")
            for item in data.get("items", [])
            if isinstance(item, dict)
        }
        boards.append(
            {
                "path": rel(root, path),
                "version": data.get("version"),
                "selected_style": data.get("selected_style"),
                "styles": sorted(i for i, k in kinds.items() if k == "style" and i),
                "style_revisions": sorted(
                    f"{item.get('id')}@{item.get('revision')}"
                    for item in data.get("items", [])
                    if isinstance(item, dict) and item.get("kind") == "style" and item.get("revision")
                ),
                "kinds": kinds,
            }
        )
    for path in sorted((root / "artbook/reviews").glob("*.json")):
        data = read_json(path) or {}
        reviews.append(
            {
                "path": rel(root, path),
                "board_version": data.get("board_version"),
                "selected_style": data.get("selected_style"),
                "comments": [c for c in data.get("comments", []) if isinstance(c, dict)],
            }
        )
    return boards, reviews


def collect_comments(root, boards, reviews, translations):
    comments = []
    data = read_json(root / "studio/comments.json")
    entries = data.get("comments", []) if isinstance(data, dict) else data or []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        comments.append(
            {
                "source": "studio/comments.json",
                "artifact": entry.get("artifact"),
                "scene": entry.get("scene"),
                "text": entry.get("text", ""),
                "created_at": entry.get("created_at"),
                "stage": stage_of_artifact(root, entry.get("artifact"), translations),
            }
        )
    kinds = {b["version"]: b["kinds"] for b in boards}
    for review in reviews:
        for entry in review["comments"]:
            kind = kinds.get(review["board_version"], {}).get(entry.get("item_id"))
            comments.append(
                {
                    "source": review["path"],
                    "artifact": review["path"],
                    "item_id": entry.get("item_id"),
                    "text": entry.get("text", ""),
                    "created_at": entry.get("created_at"),
                    "stage": BOARD_KIND_STAGE.get(kind, "style"),
                }
            )
    return comments


def collect_renders(root, project):
    inventory = {}
    pointer = (project.get("artifacts") or {}).get("render_inventory")
    path = inside(root, pointer) if pointer else None
    data = read_json(path) if path else None
    for asset in (data or {}).get("assets", []):
        if isinstance(asset, dict) and asset.get("id"):
            inventory[asset["id"]] = asset
    jobs = []
    for folder in sorted((root / "renders").glob("*/attempts")):
        job = folder.parent.name
        receipts = []
        for receipt_path in sorted(
            folder.glob("v*.json"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0)
        ):
            receipt = read_json(receipt_path) or {}
            receipts.append(
                {
                    "path": rel(root, receipt_path),
                    "status": receipt.get("status", "unknown"),
                    "style": style_key(receipt.get("style_used")),
                    "created_at": receipt.get("created_at"),
                    "requested_at": receipt.get("requested_at"),
                    "approved_text_sha256": receipt.get("approved_text_sha256"),
                    "error": receipt.get("error"),
                }
            )
        asset = inventory.get(job, {})
        selected = (asset.get("selected") or {}).get("attempt")
        succeeded = [r for r in receipts if r["status"] == "succeeded"]
        jobs.append(
            {
                "id": job,
                "kind": asset.get("kind", "scene"),
                "attempts": len(receipts),
                "statuses": dict(Counter(r["status"] for r in receipts)),
                "styles": sorted({r["style"] for r in receipts if r["style"]}),
                "selected_attempt": selected,
                "rejected": (
                    len([r for r in succeeded if r["path"] != selected]) if selected else 0
                ),
                "receipts": receipts,
            }
        )
    return jobs


def run_audit(root):
    try:
        done = subprocess.run(
            [sys.executable, "-B", str(AUDIT), str(root), "--quiet"],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"ran": False, "error": str(error)}
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    if not lines or not AUDIT_VERDICT.match(lines[0]):
        # The audit itself did not run (an old Python, a crash): that is not a book problem.
        error = (done.stderr.strip().splitlines() or ["no output"])[-1]
        return {"ran": False, "error": f"the audit did not run: {error}"}
    return {"ran": True, "passed": done.returncode == 0, "problems": lines[1:]}


def scene_ids(root, project):
    pointer = (project.get("artifacts") or {}).get("manuscript")
    path = inside(root, pointer) if pointer else None
    if path is None or not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    return re.findall(r"(?m)^##\s+([A-Za-z0-9-]+)\s*\|", text)


def cast_ids(root, project):
    pointer = (project.get("artifacts") or {}).get("characters") or "characters/index.json"
    path = inside(root, pointer) if isinstance(pointer, str) else None
    data = read_json(path) if path and path.is_file() else None
    return {c.get("id") for c in (data or {}).get("characters", []) if isinstance(c, dict) and c.get("id")}


def shape(root, project):
    """Scene IDs in order with the number of paragraphs in each: a translation keeps it."""
    pointer = (project.get("artifacts") or {}).get("manuscript")
    path = inside(root, pointer) if pointer else None
    if path is None or not path.is_file():
        return None
    found, current = [], None
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8")):
        heading = re.match(r"##\s+([A-Za-z0-9-]+)\s*\|", block.strip())
        if heading:
            current = [heading[1], 0]
            found.append(current)
        elif current is not None and block.strip() and not block.lstrip().startswith("#"):
            current[1] += 1
    return [tuple(item) for item in found] or None


def image_names(root):
    """Content-addressed images (assets/images/<sha256>.*) of a book."""
    folder = root / "assets/images"
    return {path.stem for path in folder.glob("*") if len(path.stem) == 64} if folder.is_dir() else set()


def collect_siblings(root, project):
    """Other books in the same library that look like this book in another language."""
    library = root.parent
    mine = set(scene_ids(root, project))
    language = project.get("language")
    listed = {t.get("language") for t in project.get("translations") or [] if isinstance(t, dict)}
    siblings = []
    for other in sorted(library.glob("*/project.json")):
        if other.parent == root:
            continue
        data = read_json(other)
        if not isinstance(data, dict):
            continue
        theirs = set(scene_ids(other.parent, data))
        shared = mine & theirs
        # Scene IDs S01-S06 are shared by many unrelated books: also require the same
        # cast (character IDs) or the same images before calling it a split translation.
        identity = (
            (cast_ids(root, project) & cast_ids(other.parent, data))
            or (image_names(root) & image_names(other.parent))
            or (shape(root, project) and shape(root, project) == shape(other.parent, data))
        )
        if (
            data.get("language")
            and data.get("language") != language
            and data.get("language") not in listed
            and mine
            and identity
            and len(shared) * 2 >= max(len(mine), len(theirs))
        ):
            siblings.append(
                {
                    "id": data.get("id", other.parent.name),
                    "path": other.parent.name,
                    "language": data.get("language"),
                    "title": data.get("title"),
                    "shared_scenes": sorted(shared),
                }
            )
    return siblings


def brief_field(root, project, name):
    pointer = (project.get("artifacts") or {}).get("brief")
    candidates = [inside(root, pointer)] if isinstance(pointer, str) else []
    candidates += sorted((root / "brief").glob("v*.md"), reverse=True)
    for path in candidates:
        if path is not None and path.is_file():
            match = re.search(rf"^\s*[-*]\s+\*\*{re.escape(name)}:\*\*\s*(.+)$",
                              path.read_text(encoding="utf-8"), re.MULTILINE)
            if match:
                return match[1].strip()
    return ""


def keywords(*texts):
    return {word.lower() for text in texts for word in WORD.findall(text or "")}


def collect_related(root, project, siblings):
    """Other books in the library that share the reader, the real place or title and
    ID words: an abandoned first attempt at the same book, for example."""
    library = root.parent
    mine = {
        "reader": keywords(brief_field(root, project, "Reader")),
        "place": keywords(brief_field(root, project, "Real places")),
        "title": keywords(project.get("title"), project.get("id", root.name).replace("-", " ")),
    }
    split = {s["path"] for s in siblings}
    related = []
    for other in sorted(library.glob("*/project.json")):
        if other.parent == root or other.parent.name in split:
            continue
        data = read_json(other)
        if not isinstance(data, dict):
            continue
        theirs = {
            "reader": keywords(brief_field(other.parent, data, "Reader")),
            "place": keywords(brief_field(other.parent, data, "Real places")),
            "title": keywords(data.get("title"), data.get("id", other.parent.name).replace("-", " ")),
        }
        shared = {key: sorted(mine[key] & theirs[key]) for key in mine if mine[key] & theirs[key]}
        if shared:
            related.append({"id": data.get("id", other.parent.name), "path": other.parent.name,
                            "language": data.get("language"), "title": data.get("title"), "shared": shared})
    return related


def version_events(root, versions):
    """File modification times of the brief, manuscript and scene-spec versions. A copy
    or a fresh checkout resets them, so they are leads, not proof."""
    events = []
    families = {key: versions.get(key, {}) for key in ("brief", "manuscript")}
    for scene, langs in versions.get("scene_specs", {}).items():
        families[f"spec:{scene}"] = langs
    for family, langs in families.items():
        for paths in langs.values():
            for relative in paths:
                path = root / relative
                stamp = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
                events.append({"at": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": f"version:{family.split(':')[0]}",
                               "path": relative, "summary": "file modified (mtime)"})
    return events


def signal(stage, kind, count, evidence, note):
    return {"stage": stage, "kind": kind, "count": count, "evidence": evidence, "note": note}


def first_approval(history, approval):
    """The time of the first recorded primary approval (approval_history), else None.
    Without a history only the date of the latest approval is known."""
    times = [
        event.get("recorded_at") for event in history or []
        if isinstance(event, dict) and event.get("kind") == "manuscript"
        and isinstance(event.get("recorded_at"), str)
    ]
    return min(times) if times else None


def collect_signals(versions, boards, reviews, comments, jobs, audit, siblings, approval=None, related=(),
                    history=None):
    signals = []
    for key, (stage, _) in FAMILIES.items():
        if key == "artbook_board":
            continue
        for lang, paths in versions.get(key, {}).items():
            if len(paths) > 1:
                where = f" ({lang})" if lang else ""
                signals.append(
                    signal(
                        "translation" if lang else stage,
                        f"{key}_revisions",
                        len(paths) - 1,
                        paths,
                        f"{len(paths)} versions of the {key}{where}",
                    )
                )
    for scene, langs in versions.get("scene_specs", {}).items():
        for lang, paths in langs.items():
            if len(paths) > 1 and not lang:
                signals.append(
                    signal("story", "scene_spec_revisions", len(paths) - 1, paths,
                           f"{len(paths)} versions of the {scene} spec")
                )
    chosen = []
    for item in boards + reviews:
        if item["selected_style"] and item["selected_style"] not in chosen:
            chosen.append(item["selected_style"])
    rendered = sorted({s.split("@")[0] for job in jobs for s in job["styles"]})
    styles = list(dict.fromkeys(chosen + rendered))
    if len(styles) > 1:
        signals.append(
            signal("style", "style_changed", len(styles) - 1,
                   [i["path"] for i in boards + reviews if i["selected_style"]],
                   "styles selected or rendered in order: " + " -> ".join(styles))
        )
    for kind, stage in (("scene", "imagegen"), ("character", "characters")):
        group = [j for j in jobs if (j["kind"] == "character") == (kind == "character")]
        extra = sum(max(j["attempts"] - 1, 0) for j in group)
        if extra:
            signals.append(
                signal(stage, f"{kind}_regenerations", extra,
                       [r["path"] for j in group if j["attempts"] > 1 for r in j["receipts"]],
                       f"{extra} generator calls beyond the first, across "
                       f"{len([j for j in group if j['attempts'] > 1])} {kind} job(s)")
            )
        failed = [r["path"] for j in group for r in j["receipts"] if r["status"] not in ("succeeded", "planned", "requested")]
        if failed:
            signals.append(signal(stage, f"{kind}_failed_calls", len(failed), failed,
                                  "receipts that did not succeed"))
    starts = sorted(r["created_at"] for j in jobs for r in j["receipts"] if r["created_at"])
    if starts:
        late = [
            c for c in comments
            if c["stage"] in ("intake", "story") and c.get("created_at") and c["created_at"] > starts[0]
        ]
        if late:
            signals.append(
                signal("story", "text_feedback_after_renders", len(late),
                       sorted({c["source"] for c in late}),
                       f"text or brief comments made after the first render ({starts[0]})")
            )
    approved_on = approval.get("approved_on") if isinstance(approval, dict) else None
    approved_at = first_approval(history, approval)
    submitted = [r for j in jobs for r in j["receipts"] if r["status"] != "planned"]
    undated = [r["path"] for r in submitted if not (r.get("requested_at") or r["created_at"])]
    early = []
    for r in submitted:
        when = r.get("requested_at") or r["created_at"]
        if not when or r.get("approved_text_sha256"):
            continue  # undated: reported apart; a receipt naming an approval came after one
        if approved_at is None and not isinstance(approved_on, str):
            early.append(r["path"])
        elif approved_at is not None and when < approved_at:
            early.append(r["path"])
        elif approved_at is None and when[:10] < approved_on:
            early.append(r["path"])
    if undated:
        signals.append(signal("imagegen", "undated_receipts", len(undated), undated,
                              "receipts without a time: they cannot be placed before or after the approval"))
    if early:
        signals.append(
            signal("story", "renders_before_approval", len(early), early,
                   f"generator calls before the manuscript was approved ({approved_on})"
                   if isinstance(approved_on, str)
                   else "generator calls, but project.json has no manuscript_approval")
        )
    for stage, count in sorted(Counter(c["stage"] for c in comments).items()):
        signals.append(signal(stage, "comments", count,
                              sorted({c["source"] for c in comments if c["stage"] == stage}),
                              f"{count} owner comment(s) on this stage"))
    themed = defaultdict(list)
    for comment in comments:
        for theme, pattern in THEMES.items():
            if pattern.search(comment.get("text") or ""):
                themed[theme].append(comment)
    for theme, found in sorted(themed.items()):
        sources = sorted({c["source"] for c in found})
        signals.append(signal("characters", "comment_themes", len(found), sources,
                              f"{len(found)} owner comment(s) about {theme}"))
        dates = sorted({c["created_at"][:10] for c in found if isinstance(c.get("created_at"), str)})
        if len(dates) > 1:
            signals.append(
                signal("characters", "recurring_complaint", len(dates), sources,
                       f"owner comments about {theme} on {len(dates)} dates ({', '.join(dates)}): the "
                       "complaint came back after a fix; look for the mechanism, not the symptom")
            )
    if audit.get("ran") and not audit.get("passed"):
        signals.append(signal("audit", "audit_problems", len(audit.get("problems", [])),
                              ["project.json"], "the audit does not pass now"))
    for book in related:
        reasons = "; ".join(f"{key}: {', '.join(words)}" for key, words in book["shared"].items())
        signals.append(
            signal("intake", "related_book", 1, [f"../{book['path']}/project.json"],
                   f"book '{book['id']}' shares {reasons}: an earlier or abandoned attempt at the same book?")
        )
    for sibling in siblings:
        signals.append(
            signal("translation", "split_translation", 1, [f"../{sibling['path']}/project.json"],
                   f"book '{sibling['id']}' ({sibling['language']}) shares "
                   f"{len(sibling['shared_scenes'])} scene IDs but is a separate book, "
                   "not an entry of translations")
        )
    return signals


def timeline(root, notes, audit):
    project = read_json(root / "project.json")
    if not isinstance(project, dict):
        raise ValueError(f"{root / 'project.json'} is missing or not a JSON object")
    translations = [
        t["language"] for t in project.get("translations") or []
        if isinstance(t, dict) and t.get("language")
    ]
    versions = collect_versions(root, project)
    boards, reviews = collect_styles(root)
    comments = collect_comments(root, boards, reviews, translations)
    jobs = collect_renders(root, project)
    audit_report = run_audit(root) if audit else {"ran": False}
    siblings = collect_siblings(root, project)
    related = collect_related(root, project, siblings)
    events = version_events(root, versions) + [
        {"at": r["created_at"], "kind": f"render:{r['status']}", "path": r["path"],
         "summary": f"{j['id']} {r['style'] or ''}".strip()}
        for j in jobs for r in j["receipts"] if r["created_at"]
    ] + [
        {"at": c["created_at"], "kind": f"comment:{c['stage']}", "path": c["source"],
         "summary": c["text"][:200]}
        for c in comments if c.get("created_at")
    ]
    events.sort(key=lambda e: e["at"])
    note_files = []
    for note in notes:
        text = note.read_text(encoding="utf-8")
        note_files.append({"path": str(note), "lines": len(text.splitlines())})
    for board in boards:
        board.pop("kinds")
    for review in reviews:
        review["comments"] = len(review["comments"])
    return {
        "schema_version": SCHEMA_VERSION,
        "book": project.get("id", root.name),
        "title": project.get("title"),
        "language": project.get("language"),
        "translations": translations,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "notes": note_files,
        "versions": versions,
        "styles": {"boards": boards, "reviews": reviews},
        "renders": jobs,
        "comments": comments,
        "events": events,
        "audit": audit_report,
        "siblings": siblings,
        "related_books": related,
        "approval_history": [e for e in project.get("approval_history") or [] if isinstance(e, dict)],
        "signals": collect_signals(versions, boards, reviews, comments, jobs, audit_report, siblings,
                                   project.get("manuscript_approval"), related,
                                   [e for e in project.get("approval_history") or [] if isinstance(e, dict)
                                    and e.get("language") in (None, project.get("language"))]),
    }


def check_summary(data, book=None):
    """Return a list of problems in a retro summary. With ``book`` (the book folder),
    also check that the evidence exists there and the proposal files in the Kit."""
    problems = []

    def need(condition, message):
        if not condition:
            problems.append(message)

    if not isinstance(data, dict):
        return ["summary is not a JSON object"]
    need(data.get("schema_version") == SCHEMA_VERSION, f"schema_version must be {SCHEMA_VERSION}")
    need(isinstance(data.get("book"), str) and data.get("book"), "book is required")
    need(isinstance(data.get("date"), str) and DATE.fullmatch(data.get("date") or ""),
         "date must be YYYY-MM-DD")
    need(data.get("status") in STATUSES, f"status must be one of {', '.join(STATUSES)}")
    report = data.get("report")
    need(isinstance(report, str) and report.startswith("retro/") and report.endswith(".md"),
         "report must be the retro/<date>.md path")
    findings = data.get("findings")
    proposals = data.get("proposals")
    need(isinstance(findings, list), "findings must be a list")
    need(isinstance(proposals, list), "proposals must be a list")
    if problems:
        return problems
    finding_ids = [f.get("id") for f in findings if isinstance(f, dict)]
    proposal_ids = [p.get("id") for p in proposals if isinstance(p, dict)]
    need(all(isinstance(i, str) and i.strip() for i in finding_ids + proposal_ids),
         "every finding and proposal needs a non-empty id")
    for finding in findings:
        if isinstance(finding, dict):
            need(isinstance(finding.get("proposals"), list), f"{finding.get('id')}: proposals must be a list")
            for ref in finding.get("proposals") or []:
                proposal = next((p for p in proposals if isinstance(p, dict) and p.get("id") == ref), None)
                if proposal is not None:
                    need(finding.get("id") in (proposal.get("findings") or []),
                         f"{finding.get('id')}: {ref} does not name it back in its findings")
    need(len(set(finding_ids)) == len(findings), "finding IDs must be present and unique")
    need(len(set(proposal_ids)) == len(proposals), "proposal IDs must be present and unique")
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        key = finding.get("id")
        need(finding.get("stage") in STAGES, f"{key}: stage must be one of {', '.join(STAGES)}")
        for field in ("title", "what_happened", "root_cause"):
            need(isinstance(finding.get(field), str) and finding[field].strip(), f"{key}: {field} is required")
        evidence = finding.get("evidence")
        need(isinstance(evidence, list) and evidence, f"{key}: evidence needs at least one path")
        for path in evidence or []:
            relative = isinstance(path, str) and path and not path.startswith("/") and "\\" not in path
            need(relative, f"{key}: evidence path {path!r} must be relative to the book")
            if relative and book is not None:
                target = (book / path.split("#")[0]).resolve()
                need(target.is_relative_to(book.parent) and target.exists(),
                     f"{key}: evidence {path} does not exist in {book.name}")
        cost = finding.get("cost")
        need(isinstance(cost, dict), f"{key}: cost is required")
        for name, value in (cost or {}).items():
            if name != "note":
                need(isinstance(value, int) and value >= 0, f"{key}: cost.{name} must be a count")
        for ref in finding.get("proposals", []):
            need(ref in proposal_ids, f"{key}: unknown proposal {ref}")
    for proposal in proposals:
        if not isinstance(proposal, dict):
            continue
        key = proposal.get("id")
        skill = proposal.get("skill")
        need(isinstance(skill, str) and SKILL.fullmatch(skill), f"{key}: skill must be a story-* skill name")
        path = proposal.get("file")
        inside_skill = isinstance(path, str) and isinstance(skill, str) and f"skills/{skill}/" in path
        need(inside_skill, f"{key}: file must be a path inside skills/{skill}/")
        if inside_skill and not proposal.get("new_file"):
            target = SKILLS / path.split("skills/", 1)[1]
            need(target.is_file(), f"{key}: {path} does not exist in the Kit (set \"new_file\": true for a new file)")
        for field in ("change", "effect"):
            need(isinstance(proposal.get(field), str) and proposal[field].strip(), f"{key}: {field} is required")
        refs = proposal.get("findings")
        need(isinstance(refs, list) and refs, f"{key}: findings must name at least one finding")
        for ref in refs or []:
            need(ref in finding_ids, f"{key}: unknown finding {ref}")
    return problems


def aggregate(library):
    books, invalid = [], []
    stages = defaultdict(lambda: {"findings": 0, "rewrites": 0, "regenerations": 0})
    skills = defaultdict(lambda: {"proposals": 0, "books": set()})
    for path in sorted(library.glob("*/retro/*.json")):
        if not DATE.match(path.stem):
            continue
        data = read_json(path)
        problems = check_summary(data, path.parent.parent)
        name = path.relative_to(library).as_posix()
        if problems:
            invalid.append({"path": name, "problems": problems})
            continue
        books.append({"path": name, "book": data["book"], "date": data["date"],
                      "status": data["status"], "findings": len(data["findings"])})
        for finding in data["findings"]:
            total = stages[finding["stage"]]
            total["findings"] += 1
            for field in ("rewrites", "regenerations"):
                total[field] += finding["cost"].get(field, 0)
        for proposal in data["proposals"]:
            skills[proposal["skill"]]["proposals"] += 1
            skills[proposal["skill"]]["books"].add(data["book"])
    return {
        "schema_version": SCHEMA_VERSION,
        "retros": books,
        "invalid": invalid,
        "by_stage": {s: dict(stages[s]) for s in STAGES if s in stages},
        "by_skill": {
            s: {"proposals": v["proposals"], "books": sorted(v["books"])}
            for s, v in sorted(skills.items())
        },
    }


def emit(data, output):
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if output:
        if output.exists():
            raise SystemExit(f"{output} exists; retro files are never overwritten")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("timeline", help="collect the evidence for one book")
    one.add_argument("project", type=Path, help="book directory with project.json")
    one.add_argument("--notes", type=Path, action="append", default=[],
                     help="owner feedback or transcript excerpt (repeatable)")
    one.add_argument("--no-audit", dest="audit", action="store_false",
                     help="do not run audit_project.py")
    one.add_argument("--output", type=Path, help="write the JSON here instead of stdout")
    check = commands.add_parser("check", help="validate a retro summary")
    check.add_argument("summary", type=Path)
    check.add_argument("--book", type=Path,
                       help="book folder for the evidence paths (default: the folder above retro/)")
    many = commands.add_parser("aggregate", help="totals across the retros of a library")
    many.add_argument("library", type=Path)
    many.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "timeline":
            for note in args.notes:
                if not note.is_file():
                    raise ValueError(f"No notes file at {note}")
            emit(timeline(args.project.resolve(), args.notes, args.audit), args.output)
        elif args.command == "check":
            book = args.book.resolve() if args.book else args.summary.resolve().parent.parent
            if not (book / "project.json").is_file():
                if args.book:
                    raise ValueError(f"{args.book} has no project.json")
                book = None
            problems = check_summary(read_json(args.summary), book)
            if book is None:
                print("note: no book folder found; evidence paths were not checked (use --book)", file=sys.stderr)
            if problems:
                print(f"retro summary invalid: {len(problems)} problems")
                print("\n".join(problems))
                raise SystemExit(1)
            print("retro summary valid")
        else:
            emit(aggregate(args.library.resolve()), args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"retro: {error}\n")


if __name__ == "__main__":
    main()
