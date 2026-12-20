#!/usr/bin/env python3
"""Compose a scene's render prompt, review checks and plan job from the project files.

The prompt is assembled from the scene spec's `## Render brief`, the visible
characters and their states, the world register (time of day, places, props and
continuity constraints for everything not in the frame) and the selected style.

A character's turnaround sheet fixes identity only: the prompt says not to copy its
facial expression or head tilt, attaches the character's expression sheet
(`<character>-expressions`) with the row to use, and puts the spec's `Emotion:` lines
and the hands lines in their own FACES AND BODY block after the characters.

Each composition is frozen in its own `scenes/<S>/attempts/vNN/` folder: the prompt,
the checks, the style used, a copy of the spec and the ordered inputs with their
hashes. A folder is reused only when all of them are identical; any other change makes
a new folder, so a receipt never points at files that changed after the call.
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
import hashlib
import json
import re
import sys
from pathlib import Path

import board_schema
import expressions
import world_state
from style_status import project_path, read_object, selected_style

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-write/scripts"))
from story_text import parse_manuscript, read_aloud_text  # noqa: E402

SPEC = re.compile(r"spec-v([0-9]+)\.md$")
ATTEMPT = re.compile(r"v([0-9]+)$")
SECTION = re.compile(r"^## +(.+?)\s*$", re.MULTILINE)
CANDIDATE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# Sections the composer reads; notes for people may use these too.
READ_SECTIONS = {"render brief", "must show", "must not show", "anchor"}
NOTE_SECTIONS = {"notes", "placement", "reveal", "known", "reader notes", "text area"}
EXPRESSIONS = "-expressions"
FROZEN = ("prompt.md", "checks.json", "style.json", "spec.md", "inputs.json")


def latest(paths, pattern):
    found = [(int(m[1]), p) for p in paths if (m := pattern.search(p.name))]
    return max(found)[1] if found else None


def sections(text):
    parts = SECTION.split(text)
    return {
        title.strip().lower(): body.strip()
        for title, body in zip(parts[1::2], parts[2::2])
    }


def bullets(body):
    """Every criterion of a section: bullets, and plain lines too (they are not dropped)."""
    items = []
    for line in body.splitlines():
        text = line.strip()
        if not text:
            continue
        items.append(text[2:].strip() if text.startswith(("- ", "* ")) else text)
    return [item for item in items if item]


def anchor_text(body):
    """The exact quote of a `## Anchor` section, without quote marks or `>`."""
    lines = [line.strip().lstrip(">").strip() for line in body.splitlines() if line.strip()]
    text = " ".join(lines).strip()
    return text.strip("\"“”«»„").strip()


def read_spec(root, scene, scene_text=None):
    spec = latest(project_path(root, f"scenes/{scene}").glob("spec-v*.md"), SPEC)
    if spec is None:
        raise ValueError(f"{scene}: no scenes/{scene}/spec-vNN.md")
    text = spec.read_text(encoding="utf-8")
    found = sections(text)
    brief = found.get("render brief")
    if not brief:
        raise ValueError(f"{scene}: {spec.name} has no '## Render brief' section")
    warnings = []
    ignored = sorted(set(found) - READ_SECTIONS - NOTE_SECTIONS)
    if ignored:
        warnings.append(f"{scene}: {spec.name} sections not read by the composer: "
                        + ", ".join(f"'## {name}'" for name in ignored))
    anchor = anchor_text(found.get("anchor", ""))
    if "anchor" not in found:
        warnings.append(f"{scene}: {spec.name} has no '## Anchor' with the exact words of the scene")
    elif scene_text is not None:
        if not anchor:
            raise ValueError(f"{scene}: {spec.name} has an empty '## Anchor'")
        if " ".join(read_aloud_text(anchor).split()) not in scene_text:
            raise ValueError(f"{scene}: the '## Anchor' of {spec.name} is not in the approved text of "
                             f"{scene}: \"{anchor[:80]}\"")
    return {
        "path": spec.relative_to(root).as_posix(),
        "text": text,
        "brief": brief,
        "anchor": anchor or None,
        "must_show": bullets(found.get("must show", "")),
        "must_not_show": bullets(found.get("must not show", "")),
        "warnings": warnings,
    }


def scene_words(source, scene):
    """The read-aloud words of one scene, whitespace collapsed, for the anchor check."""
    for entry in parse_manuscript(source)["scenes"]:
        if entry["id"] == scene:
            return " ".join(" ".join(entry["paragraphs"]).split())
    return None


def text_of(item):
    """Generator text: the `prompt` field, else the reader-language description."""
    return (item.get("prompt") or item.get("description") or "").strip().rstrip(".")


def sentence(text):
    return text[:1].upper() + text[1:] if text else text


def scene_titles(source):
    return {
        m[1]: m[2].strip()
        for m in re.finditer(r"^## (S[0-9]+) \| (.+?) \|", source, re.MULTILINE)
    }


def style_card(root, board, items):
    style = selected_style(root, board)
    if style is None:
        raise ValueError("No style is selected on the art-book board: make the style studies first "
                         "(study_job.py <book> --next lists what is missing) and let the owner choose")
    card = items[style["id"]]
    if "prompt" not in card:
        raise ValueError(
            f"Style card {style['id']} needs a 'prompt' file with the style text"
        )
    return style, card


def compose(root, scene, aspect, generator, settings):
    project = read_object(root / "project.json")
    paths = project["artifacts"]
    board = read_object(project_path(root, paths["artbook_board"]))
    problems = board_schema.board_problems(board)
    if problems:
        raise ValueError("The art-book board is invalid: " + "; ".join(problems[:5]))
    items = {item["id"]: item for item in board["items"]}
    style, card = style_card(root, board, items)
    style_text = project_path(root, card["prompt"]).read_text(encoding="utf-8").strip()

    register = read_object(project_path(root, paths["characters"]))
    cast = {c["id"]: c for c in register["characters"]}
    visible = register["scenes"].get(scene, {}).get("visible", [])

    world, frames = None, {}
    source = project_path(root, register["source_manuscript"]).read_text(
        encoding="utf-8"
    )
    if "world" in paths:
        world = read_object(project_path(root, paths["world"]))
        order = world_state.scene_order(project, source)
        if scene not in order:
            raise ValueError(f"{scene} is not in the scene order")
        frames, problems = world_state.resolve(world, order)
        if problems:
            raise ValueError("World register is inconsistent: " + "; ".join(problems))
    approved = paths.get("manuscript")
    approved_source = (
        project_path(root, approved).read_text(encoding="utf-8")
        if isinstance(approved, str)
        else source
    )
    spec = read_spec(root, scene, scene_words(approved_source, scene))
    title = scene_titles(source).get(scene)

    inputs = [
        {
            "role": "style",
            "id": f"{style['id']}@{style['revision']}",
            "path": card["image"],
        }
    ]
    reference_lines = [
        (
            f"Style study ({style['id']}): match its medium, line, palette and finish only; "
            "do not copy its composition or poses."
        )
    ]
    names = expressions.character_names(register)
    emotions = expressions.emotion_lines(spec["must_show"], names)
    visible_ids = list(dict.fromkeys(entry["character"] for entry in visible))
    hands = expressions.hands_needed(
        [spec["brief"], *spec["must_show"]], visible_ids, names
    )
    character_lines, character_checks, face_lines, hand_checks, people = [], [], [], [], []
    for entry in visible:
        character = cast[entry["character"]]
        state = next(s for s in character["states"] if s["id"] == entry["state"])
        line = f"- {character['name']}: {text_of(character)}."
        look = text_of(state)
        # A state with no prompt of its own falls back to its description; the default
        # state adds nothing when it only repeats the character.
        if look and (entry["state"] != "default" or look != text_of(character)):
            line += f" In this scene: {look}."
        character_lines.append(line)
        character_checks.append(
            f"{character['name']} ({entry['character']}/{entry['state']}) matches the reference's identity "
            "(face shape, hair, clothes), with the expression from the spec"
        )
        if (ref := state.get("reference_item")) and ref in items:
            inputs.append(
                {
                    "role": "character",
                    "id": f"{entry['character']}/{entry['state']}",
                    "path": items[ref]["image"],
                }
            )
            reference_lines.append(
                f"{character['name']} ({entry['state']}): match face shape, hair, proportions and clothing; "
                "do not copy the facial expression or head tilt from this sheet."
            )
        emotion = emotions.get(entry["character"])
        sheet = items.get(f"{entry['character']}{EXPRESSIONS}")
        if sheet and sheet.get("kind") == "character" and sheet.get("image") \
                and not any(i["id"] == sheet["id"] for i in inputs):
            inputs.append({"role": "expressions", "id": sheet["id"], "path": sheet["image"]})
            reference_lines.append(
                f"{character['name']} expression sheet: use only the row labelled '{emotion['emotion']}' "
                "for the face."
                if emotion
                else f"{character['name']} expression sheet: use only the row that matches the emotion "
                "in FACES AND BODY for the face."
            )
        if emotion:
            face_lines.append(
                f"- {character['name']}: {emotion['emotion']}"
                + (f"; {emotion['body']}" if emotion["body"] else "")
                + "."
            )
        if entry["character"] in hands and entry["character"] not in [p["character"] for p in people]:
            face_lines.append(
                f"- Draw {character['name']}'s hands as a distinct left and right hand: five fingers each, "
                "the thumb on the correct side, palm or back as the action needs (palms on the surface "
                "when pushing), never two mirrored copies."
            )
            hand_checks.append(
                f"{character['name']}'s hands: five fingers each, left/right and palm side consistent "
                "with the action, no mirrored copies"
            )
        if entry["character"] not in [p["character"] for p in people]:
            people.append({
                "character": entry["character"],
                "name": character["name"],
                "emotion": emotion["emotion"] if emotion else None,
                "hands": entry["character"] in hands,
            })

    time_line, place_lines, continuity = "", [], []
    if world:
        data = world["scenes"][scene]
        time_line = data["time"] + (f"; {data['light']}" if data.get("light") else "")
        shown = {entry["subject"] for entry in data.get("visible", [])}
        for subject in world["subjects"]:
            if subject["id"] in shown:
                state = world_state.state_of(subject, frames[scene][subject["id"]])
                if state is not None and state.get("exists") is False:
                    raise ValueError(
                        f"{scene}: {subject['id']} is listed as visible, but its state there "
                        f"({state['id']}) does not exist yet or any more: fix the world register"
                    )
            state = world_state.state_of(subject, frames[scene][subject["id"]])
            # A state without its own prompt looks like the subject itself.
            look = (state.get("prompt") or "").strip().rstrip(".") or text_of(subject)
            name = subject["name"]
            if subject["id"] in shown:
                shape = text_of(subject)
                place_lines.append(
                    f"- {name}: {shape}; {look}."
                    if look != shape
                    else f"- {name}: {shape}."
                )
                if (ref := state.get("reference_item")) and ref in items:
                    inputs.append(
                        {
                            "role": "setting",
                            "id": f"{subject['id']}/{state['id']}",
                            "path": items[ref]["image"],
                        }
                    )
                    reference_lines.append(
                        f"{subject['name']} ({state['id']}): match its design."
                    )
            elif state.get("exists") is False:
                continuity.append(
                    f"{sentence(name)} ({text_of(subject)}) must not appear anywhere "
                    "in the frame: it does not exist at this point in the story."
                )
            elif subject["kind"] != "condition":
                continuity.append(
                    f"If {name} appears anywhere, it looks like this: {look}."
                )
            else:
                continuity.append(f"{sentence(name)}: {look}.")

    must_not = [
        *spec["must_not_show"],
        "Characters other than those listed.",
        "Duplicated characters or repeated copies of the same building or prop.",
        "Text, letters, numbers, signatures or frames.",
    ]
    numbered = "\n".join(f"{n}. {line}" for n, line in enumerate(reference_lines, 1))
    blocks = [
        f"Make one {aspect} illustration for a children's picture book: scene {scene}"
        + (f', "{title}"' if title else "")
        + ".",
        f"Attached reference images, in this order:\n{numbered}",
        f"SCENE\n{spec['brief']}",
    ]
    if time_line:
        blocks.append(
            f"TIME AND LIGHT\n{time_line}. Anything seen through windows or doors matches this time."
        )
    if character_lines:
        blocks.append(
            "CHARACTERS IN THE FRAME (no others)\n" + "\n".join(character_lines)
        )
    if face_lines:
        blocks.append(
            "FACES AND BODY (each face shows this emotion, not the reference sheet's)\n"
            + "\n".join(face_lines)
        )
    if place_lines:
        blocks.append("PLACES AND PROPS IN THE FRAME\n" + "\n".join(place_lines))
    if continuity:
        blocks.append(
            "CONTINUITY (whole frame, background included)\n"
            + "\n".join(f"- {line}" for line in continuity)
        )
    emotion_bullets = {value["line"] for value in emotions.values()}
    other_must = [line for line in spec["must_show"] if line not in emotion_bullets]
    if other_must:
        blocks.append(
            "MUST SHOW\n" + "\n".join(f"- {line}" for line in other_must)
        )
    blocks.append("MUST NOT SHOW\n" + "\n".join(f"- {line}" for line in must_not))
    blocks.append(f"STYLE\n{style_text}")
    prompt = "\n\n".join(blocks) + "\n"

    checks = {
        "scene": scene,
        "spec": spec["path"],
        "anchor": spec["anchor"],
        "time": time_line or None,
        "must_show": [*spec["must_show"], *character_checks],
        "hands": hand_checks,
        "people": people,
        "continuity": continuity,
        "must_not_show": must_not,
    }
    job_settings = {"aspect": aspect, **settings}
    frozen = {
        "prompt.md": prompt,
        "checks.json": json.dumps(checks, ensure_ascii=False, indent=2) + "\n",
        "style.json": json.dumps({"board_version": board["version"], "style_used": style}) + "\n",
        "spec.md": spec["text"],
        "inputs.json": json.dumps(
            {
                "board_version": board["version"],
                "generator": generator,
                "settings": job_settings,
                "inputs": [{**entry, "sha256": file_sha256(root, entry["path"])} for entry in inputs],
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
    }
    folder = freeze(project_path(root, f"scenes/{scene}/attempts"), frozen)
    relative = folder.relative_to(root).as_posix()
    job = {
        "id": scene.lower(),
        "generator": generator,
        "prompt": f"{relative}/prompt.md",
        "checks": f"{relative}/checks.json",
        "settings": job_settings,
        "style_used": style,
        "inputs": inputs,
    }
    return job, spec["warnings"]


def file_sha256(root, relative):
    try:
        with project_path(root, relative).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError:
        return None


def freeze(attempts, files):
    """Reuse the latest attempt folder only when every frozen file is identical;
    otherwise write a new vNN folder. Never rewrite a file of an existing folder."""
    previous = (
        latest([p for p in attempts.glob("v*") if p.is_dir()], ATTEMPT)
        if attempts.is_dir()
        else None
    )
    if previous and all(
        (previous / name).is_file() and (previous / name).read_text(encoding="utf-8") == text
        for name, text in files.items()
    ):
        return previous
    number = int(ATTEMPT.search(previous.name)[1]) + 1 if previous else 1
    folder = attempts / f"v{number:02d}"
    folder.mkdir(parents=True)
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
    return folder


def job_key(job):
    return job["id"], (job.get("settings") or {}).get("candidate")


def update_plan(root, jobs, plan_path, scope=False):
    """Add or replace the composed jobs. With scope, every other job is retired: it
    moves to `retired` and no longer runs."""
    path = project_path(root, plan_path)
    plan = read_object(path) if path.is_file() else {"schema_version": 1, "jobs": []}
    by_id = {job_key(job): job for job in plan["jobs"]}
    if scope:
        stamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        kept = {job_key(job) for job in jobs}
        plan.setdefault("retired", []).extend(
            {**job, "retired_at": stamp} for key, job in by_id.items() if key not in kept
        )
        by_id = {}
    for job in jobs:
        by_id[job_key(job)] = job
    plan["jobs"] = list(by_id.values())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument(
        "scenes", nargs="*", help="scene IDs; default: every scene in the register"
    )
    parser.add_argument("--aspect", default="landscape 3:2")
    parser.add_argument("--generator", default="host-imagegen")
    parser.add_argument(
        "--settings", default="{}", help="JSON object of generator settings"
    )
    parser.add_argument("--plan", default="renders/plan.json")
    parser.add_argument(
        "--candidate",
        help="compose an extra candidate (a, b, ...) for the scenes: a separate job with its own "
        "receipts that does not replace the first one",
    )
    parser.add_argument(
        "--scope",
        action="store_true",
        help="the plan keeps only the jobs composed now; every other job is retired",
    )
    args = parser.parse_args()
    root = args.project.resolve()
    if args.candidate is not None and not CANDIDATE.fullmatch(args.candidate):
        parser.error("--candidate uses lowercase letters, digits and hyphens")
    try:
        settings = json.loads(args.settings)
        if not isinstance(settings, dict):
            raise ValueError("--settings must be a JSON object")
        if args.candidate is not None:
            settings["candidate"] = args.candidate
        scenes = args.scenes
        if not scenes:
            project = read_object(root / "project.json")
            register = read_object(
                project_path(root, project["artifacts"]["characters"])
            )
            scenes = list(register["scenes"])
        jobs, warnings = [], []
        for scene in scenes:
            job, notes = compose(root, scene, args.aspect, args.generator, settings)
            jobs.append(job)
            warnings += notes
        update_plan(root, jobs, args.plan, args.scope)
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
        parser.exit(1, f"Could not compose prompts: {error}\n")
    output = {
        "jobs": [
            {"id": j["id"], "prompt": j["prompt"],
             **({"candidate": j["settings"]["candidate"]} if "candidate" in j["settings"] else {})}
            for j in jobs
        ]
    }
    if warnings:
        output["warnings"] = warnings
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
