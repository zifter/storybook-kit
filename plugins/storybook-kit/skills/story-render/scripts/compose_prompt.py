#!/usr/bin/env python3
"""Compose a scene's render prompt, review checks and plan job from the project files.

The prompt is assembled from the scene spec's `## Render brief`, the visible
characters and their states, the world register (time of day, places, props and
continuity constraints for everything not in the frame) and the selected style.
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
import json
import re
from pathlib import Path

import world_state
from style_status import project_path, read_object, selected_style

SPEC = re.compile(r"spec-v([0-9]+)\.md$")
ATTEMPT = re.compile(r"v([0-9]+)$")
SECTION = re.compile(r"^## +(.+?)\s*$", re.MULTILINE)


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
    return [
        line[2:].strip() for line in body.splitlines() if line.startswith(("- ", "* "))
    ]


def read_spec(root, scene):
    spec = latest(project_path(root, f"scenes/{scene}").glob("spec-v*.md"), SPEC)
    if spec is None:
        raise ValueError(f"{scene}: no scenes/{scene}/spec-vNN.md")
    found = sections(spec.read_text(encoding="utf-8"))
    brief = found.get("render brief")
    if not brief:
        raise ValueError(f"{scene}: {spec.name} has no '## Render brief' section")
    return {
        "path": spec.relative_to(root).as_posix(),
        "brief": brief,
        "must_show": bullets(found.get("must show", "")),
        "must_not_show": bullets(found.get("must not show", "")),
    }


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


def compose(root, scene, aspect, generator, settings):
    project = read_object(root / "project.json")
    paths = project["artifacts"]
    board = read_object(project_path(root, paths["artbook_board"]))
    items = {item["id"]: item for item in board["items"]}
    style = selected_style(root, board)
    if style is None:
        raise ValueError("No style is selected on the art-book board")
    card = items[style["id"]]
    if "prompt" not in card:
        raise ValueError(
            f"Style card {style['id']} needs a 'prompt' file with the style text"
        )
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
    spec = read_spec(root, scene)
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
    character_lines, character_checks = [], []
    for entry in visible:
        character = cast[entry["character"]]
        state = next(s for s in character["states"] if s["id"] == entry["state"])
        line = f"- {character['name']}: {text_of(character)}."
        if entry["state"] != "default" or state.get("prompt"):
            line += f" In this scene: {text_of(state)}."
        character_lines.append(line)
        character_checks.append(
            f"{character['name']} ({entry['character']}/{entry['state']}) matches the reference"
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
                f"{character['name']} ({entry['state']}): match appearance, proportions and clothing exactly."
            )

    time_line, place_lines, continuity = "", [], []
    if world:
        data = world["scenes"][scene]
        time_line = data["time"] + (f"; {data['light']}" if data.get("light") else "")
        shown = {entry["subject"] for entry in data.get("visible", [])}
        for subject in world["subjects"]:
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
    if place_lines:
        blocks.append("PLACES AND PROPS IN THE FRAME\n" + "\n".join(place_lines))
    if continuity:
        blocks.append(
            "CONTINUITY (whole frame, background included)\n"
            + "\n".join(f"- {line}" for line in continuity)
        )
    if spec["must_show"]:
        blocks.append(
            "MUST SHOW\n" + "\n".join(f"- {line}" for line in spec["must_show"])
        )
    blocks.append("MUST NOT SHOW\n" + "\n".join(f"- {line}" for line in must_not))
    blocks.append(f"STYLE\n{style_text}")
    prompt = "\n\n".join(blocks) + "\n"

    checks = {
        "scene": scene,
        "spec": spec["path"],
        "time": time_line or None,
        "must_show": [*spec["must_show"], *character_checks],
        "continuity": continuity,
        "must_not_show": must_not,
    }
    attempts = project_path(root, f"scenes/{scene}/attempts")
    previous = (
        latest([p for p in attempts.glob("v*") if p.is_dir()], ATTEMPT)
        if attempts.is_dir()
        else None
    )
    if (
        previous
        and (previous / "prompt.md").is_file()
        and (previous / "prompt.md").read_text(encoding="utf-8") == prompt
    ):
        folder = previous
    else:
        number = int(ATTEMPT.search(previous.name)[1]) + 1 if previous else 1
        folder = attempts / f"v{number:02d}"
        folder.mkdir(parents=True)
        (folder / "prompt.md").write_text(prompt, encoding="utf-8")
    (folder / "checks.json").write_text(
        json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (folder / "style.json").write_text(
        json.dumps({"board_version": board["version"], "style_used": style}) + "\n",
        encoding="utf-8",
    )
    relative = folder.relative_to(root).as_posix()
    return {
        "id": scene.lower(),
        "generator": generator,
        "prompt": f"{relative}/prompt.md",
        "checks": f"{relative}/checks.json",
        "settings": {"aspect": aspect, **settings},
        "style_used": style,
        "inputs": inputs,
    }


def update_plan(root, jobs, plan_path):
    path = project_path(root, plan_path)
    plan = read_object(path) if path.is_file() else {"schema_version": 1, "jobs": []}
    by_id = {job["id"]: job for job in plan["jobs"]}
    for job in jobs:
        by_id[job["id"]] = job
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
    args = parser.parse_args()
    root = args.project.resolve()
    try:
        settings = json.loads(args.settings)
        scenes = args.scenes
        if not scenes:
            project = read_object(root / "project.json")
            register = read_object(
                project_path(root, project["artifacts"]["characters"])
            )
            scenes = list(register["scenes"])
        jobs = [
            compose(root, scene, args.aspect, args.generator, settings)
            for scene in scenes
        ]
        update_plan(root, jobs, args.plan)
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
        parser.exit(1, f"Could not compose prompts: {error}\n")
    print(
        json.dumps(
            {"jobs": [{"id": j["id"], "prompt": j["prompt"]} for j in jobs]}, indent=2
        )
    )


if __name__ == "__main__":
    main()
