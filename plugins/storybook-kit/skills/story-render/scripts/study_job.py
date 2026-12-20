#!/usr/bin/env python3
"""Plan the art book's own images: style studies, turnaround and expression sheets,
the height line-up, place and prop cards, and the cover.

Scene composition (compose_prompt.py) needs a chosen style with a study image and a
prompt file, and an approved cast. Those come from these study jobs, so they are
planned here, without a selected style for the style options themselves:

  study_job.py <book> --next
      In order: style options on the board, their prompt files and study images, the
      owner's choice, a turnaround sheet per character, the height line-up, the cast
      approval. Prints every step and the first missing one with what it needs, and
      exits 1 while one is missing (text-only mode stops here).

  study_job.py <book> <id> --kind style --brief <file>
      One style option: the brief is the style description (it becomes the card's
      `prompt` file once the owner chooses it). No style needs to be selected.

  study_job.py <book> <id> --kind character|expressions|lineup|place|prop|cover --brief <file>
      [--style <style-id>] [--input <role>:<id>:<path> ...]
      Uses the selected style (or --style, to compare options): its prompt text is
      appended and its study image is the first input. The cover is planned here too,
      outside the scene order.

Each job is frozen in `artbook/studies/<id>/attempts/vNN/` (prompt.md, inputs.json)
and added to the render plan with `kind`; generate.py and record_attempt.py run and
record it like a scene, with receipts in `renders/<id>/attempts/`.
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
from pathlib import Path

import board_schema
from compose_prompt import file_sha256, freeze, update_plan
from style_status import project_path, read_object, selected_style

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "story-approve/scripts"))
import approval  # noqa: E402

# A turnaround sheet is identity, not mood: every scene's expression comes from the
# expression sheet and the spec, so the sheet's own face must be neutral.
NEUTRAL_FACE = (
    "FACE\nDraw every view and the face close-up with a neutral, relaxed face: level brows, eyes "
    "forward, mouth closed and relaxed, head straight. No smile, smirk, raised brow or pout: the sheet "
    "is identity, not mood."
)
KINDS = ("style", "character", "expressions", "lineup", "place", "prop", "cover")
DECISIONS = {
    "style": "the owner chooses one style option (Studio's art book, or selected_style on the board)",
    "character": "part of the cast approval (approval.py record --cast)",
    "expressions": "part of the cast approval (approval.py record --cast)",
    "lineup": "part of the cast approval (approval.py record --cast)",
    "place": "reviewed on the board before the scenes that show it",
    "prop": "reviewed on the board before the scenes that show it",
    "cover": "the owner approves the cover with the finished book",
}


def read_board(root, project):
    pointer = project["artifacts"].get("artbook_board")
    if not pointer:
        return None
    board = read_object(project_path(root, pointer))
    problems = board_schema.board_problems(board)
    if problems:
        raise ValueError("The art-book board is invalid: " + "; ".join(problems[:5]))
    return board


def parse_input(value, root):
    role, _, rest = value.partition(":")
    key, _, path = rest.partition(":")
    if not role or not key or not path:
        raise ValueError(f"--input {value!r}: expected <role>:<id>:<path>")
    project_path(root, path)
    return {"role": role, "id": key, "path": path}


def study(root, job_id, kind, brief, style_id=None, extra=(), aspect=None, generator="host-imagegen",
          settings=None):
    if not board_schema.is_key(job_id):
        raise ValueError("The study ID uses lowercase letters, digits and hyphens")
    if kind not in KINDS:
        raise ValueError(f"--kind must be one of {', '.join(KINDS)}")
    project = read_object(root / "project.json")
    text = brief.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"{brief} is empty")
    inputs, style_used, blocks = [], None, [text]
    if kind == "character":
        blocks.append(NEUTRAL_FACE)
    if kind != "style":
        board = read_board(root, project)
        if board is None:
            raise ValueError("No art-book board yet: plan the style options first (--kind style)")
        items = {item["id"]: item for item in board["items"]}
        chosen = selected_style(root, board)
        if style_id is None:
            if chosen is None:
                raise ValueError("No style is chosen yet: show the style options to the owner, or name one "
                                 "with --style to compare options")
            style_id = chosen["id"]
        card = items.get(style_id)
        if card is None or card["kind"] != "style":
            raise ValueError(f"{style_id} is not a style card on the board")
        if "prompt" not in card:
            raise ValueError(f"Style card {style_id} needs a 'prompt' file with the style text")
        blocks.append("STYLE\n" + project_path(root, card["prompt"]).read_text(encoding="utf-8").strip())
        style_used = {"id": style_id, "revision": card.get("revision")}
        if project_path(root, card["image"]).is_file():
            inputs.append({"role": "style", "id": f"{style_id}@{card.get('revision')}", "path": card["image"]})
    inputs += list(extra)
    job_settings = {**({"aspect": aspect} if aspect else {}), **(settings or {})}
    prompt = "\n\n".join(blocks) + "\n"
    frozen = {
        "prompt.md": prompt,
        "inputs.json": json.dumps(
            {
                "kind": kind,
                "generator": generator,
                "settings": job_settings,
                "style_used": style_used,
                "inputs": [{**entry, "sha256": file_sha256(root, entry["path"])} for entry in inputs],
                "decision": DECISIONS[kind],
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
    }
    folder = freeze(project_path(root, f"artbook/studies/{job_id}/attempts"), frozen)
    relative = folder.relative_to(root).as_posix()
    job = {
        "id": job_id,
        "kind": kind,
        "generator": generator,
        "prompt": f"{relative}/prompt.md",
        "settings": job_settings,
        "inputs": inputs,
    }
    if style_used:
        job["style_used"] = style_used
    return job


def step(name, done, detail, needs=()):
    return {"step": name, "status": "done" if done else "missing", "detail": detail, "needs": list(needs)}


def next_steps(root):
    """The bootstrap from no board to the first scene, in order."""
    project = read_object(root / "project.json")
    board = read_board(root, project)
    items = board["items"] if board else []
    styles = [item for item in items if item["kind"] == "style"]
    steps = [step("style options", bool(styles),
                  f"{len(styles)} style card(s) on the board" if styles else "no style card on the board",
                  [] if styles else ["study_job.py <book> <style-id> --kind style --brief <style-text.md> "
                                     "for each option (two or three when the brief leaves the style open)",
                                     "a style card per option on the board (kind style, revision v01)"])]
    no_prompt = [item["id"] for item in styles if "prompt" not in item
                 or not project_path(root, item["prompt"]).is_file()]
    steps.append(step("style prompt files", bool(styles) and not no_prompt,
                      "each style card has its prompt file" if styles and not no_prompt
                      else "missing: " + (", ".join(no_prompt) or "no style card"),
                      [f"{key}: a text file with the style description, linked as the card's 'prompt'"
                       for key in no_prompt]))
    no_image = [item["id"] for item in styles if not project_path(root, item["image"]).is_file()]
    steps.append(step("style study images", bool(styles) and not no_image,
                      "each style card has its study image" if styles and not no_image
                      else "missing: " + (", ".join(no_image) or "no style card"),
                      [f"generate.py --only {key} (or record_attempt.py), then the card's image" for key in no_image]))
    chosen = selected_style(root, board) if board else None
    steps.append(step("owner's style choice", chosen is not None,
                      f"{chosen['id']} {chosen['revision']}" if chosen else "no style chosen",
                      [] if chosen else ["show the options together; the owner chooses in Studio"]))
    register_path = project["artifacts"].get("characters")
    register = read_object(project_path(root, register_path)) if register_path else {"characters": []}
    cards = {item["id"]: item for item in items if item["kind"] == "character"}
    missing_cast = [c["id"] for c in register.get("characters", []) if isinstance(c, dict)
                    and (c.get("id") not in cards or not project_path(root, cards[c["id"]]["image"]).is_file())]
    steps.append(step("turnaround sheets", bool(register_path) and not missing_cast,
                      "every character has a sheet" if register_path and not missing_cast
                      else "no character register" if not register_path else "missing: " + ", ".join(missing_cast),
                      [f"study_job.py <book> {key} --kind character --brief <sheet.md>" for key in missing_cast]))
    lineup = next((item for item in items if item["id"] in approval.LINEUP), None)
    has_lineup = lineup is not None and project_path(root, lineup["image"]).is_file()
    steps.append(step("height line-up", has_lineup, "line-up card on the board" if has_lineup else "no line-up",
                      [] if has_lineup else ["study_job.py <book> lineup --kind lineup --brief <lineup.md> "
                                             "--input character:<id>:<sheet> ..."]))
    cast = approval.cast_state(root, project)
    steps.append(step("cast approval", cast["status"] == "approved", cast["status"],
                      [] if cast["status"] == "approved" else ["approval.py record <book> --cast --by owner"]))
    first = next((entry for entry in steps if entry["status"] == "missing"), None)
    return {"ready": first is None, "next": first, "steps": steps}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("id", nargs="?", help="the study ID (also its board card and render job ID)")
    parser.add_argument("--next", action="store_true", help="list the bootstrap steps and the first missing one")
    parser.add_argument("--kind", choices=KINDS)
    parser.add_argument("--brief", type=Path, help="text file with what to draw")
    parser.add_argument("--style", help="a style card to use instead of the chosen style")
    parser.add_argument("--input", action="append", default=[], metavar="ROLE:ID:PATH",
                        help="an extra reference image, in order (for example character:mia:artbook/mia.png)")
    parser.add_argument("--aspect")
    parser.add_argument("--generator", default="host-imagegen")
    parser.add_argument("--settings", default="{}", help="JSON object of generator settings")
    parser.add_argument("--plan", default="renders/plan.json")
    parser.add_argument("--scope", action="store_true", help="the plan keeps only this job; others are retired")
    args = parser.parse_args()
    root = args.project.resolve()
    try:
        if args.next:
            report = next_steps(root)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            raise SystemExit(0 if report["ready"] else 1)
        if not args.id or not args.kind or not args.brief:
            parser.error("give a study ID, --kind and --brief (or --next)")
        settings = json.loads(args.settings)
        if not isinstance(settings, dict):
            raise ValueError("--settings must be a JSON object")
        extra = [parse_input(value, root) for value in args.input]
        job = study(root, args.id, args.kind, args.brief, args.style, extra, args.aspect, args.generator, settings)
        update_plan(root, [job], args.plan, args.scope)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not plan the study: {error}\n")
    print(json.dumps({"job": job["id"], "kind": job["kind"], "prompt": job["prompt"],
                      "decision": DECISIONS[job["kind"]]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
