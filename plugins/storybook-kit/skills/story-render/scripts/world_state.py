"""Resolve and check the world register: places, props, conditions and time of day."""

import re

KINDS = {"place", "prop", "condition"}
SCENE_HEADING = re.compile(r"^#{1,6}[ \t]+(S[0-9]+)\b", re.MULTILINE)


def manuscript_paragraphs(source):
    """Return prose paragraphs and the scene ID each one belongs to."""
    paragraphs, scenes, current = [], [], None
    for part in re.split(r"\n[ \t]*\n|\n(?=#{1,6}[ \t]+)", source):
        if heading := re.match(r"^#{1,6}[ \t]+(S[0-9]+)\b", part):
            current = heading[1]
        if part.strip() and not part.lstrip().startswith("#"):
            paragraphs.append(part.lstrip("\n"))
            scenes.append(current)
    return paragraphs, scenes


def scene_order(project, source):
    planned = project.get("scene_order")
    return list(planned) if planned else SCENE_HEADING.findall(source)


def subjects_by_id(world):
    return {subject["id"]: subject for subject in world.get("subjects", [])}


def state_of(subject, state_id):
    for state in subject["states"]:
        if state["id"] == state_id:
            return state
    return None


def resolve(world, order):
    """Carry each subject's state through the scenes in reading order.

    Returns ({scene: {subject: state}}, problems). The state of a scene is the
    state after that scene's own changes; a subject listed in `visible` keeps
    the frame state given there.
    """
    subjects = subjects_by_id(world)
    current = {key: subject.get("initial") for key, subject in subjects.items()}
    scenes = world.get("scenes", {})
    frames, problems = {}, []
    for scene in order:
        data = scenes.get(scene, {})
        for change in data.get("changes", []):
            key = change["subject"]
            if key not in subjects:
                problems.append(f"{scene}: unknown world subject {key}")
                continue
            if current[key] != change["from"]:
                problems.append(
                    f"{scene}: {key} changes from {change['from']} but was "
                    f"{current[key]} after the previous scenes"
                )
            current[key] = change["to"]
        frame = dict(current)
        for entry in data.get("visible", []):
            key = entry["subject"]
            if key not in subjects:
                problems.append(f"{scene}: unknown world subject {key}")
                continue
            before_after = {
                change["from"]
                for change in data.get("changes", [])
                if change["subject"] == key
            }
            if entry["state"] != current[key] and entry["state"] not in before_after:
                problems.append(
                    f"{scene}: {key} is shown as {entry['state']} but its state "
                    f"there is {current[key]}"
                )
            frame[key] = entry["state"]
        frames[scene] = frame
    return frames, problems


def audit(world, order, paragraphs, paragraph_scenes, board_items):
    """Check the register against the manuscript, the scene plan and the board."""
    problems = []
    if world.get("schema_version") != 1:
        raise ValueError("Unsupported world register schema")
    subjects = subjects_by_id(world)
    if len(subjects) != len(world.get("subjects", [])):
        problems.append("Duplicate world subject ID")
    references = 0
    for key, subject in subjects.items():
        states = {state["id"] for state in subject["states"]}
        if len(states) != len(subject["states"]):
            problems.append(f"{key}: duplicate state ID")
        if subject.get("kind") not in KINDS:
            problems.append(f"{key}: kind must be one of {sorted(KINDS)}")
        if subject.get("initial") not in states:
            problems.append(
                f"{key}: initial state {subject.get('initial')} is not declared"
            )
        for anchor in subject.get("anchors", []):
            paragraph, start, quote = (
                anchor["paragraph"],
                anchor["start"],
                anchor["exact"],
            )
            if not (
                1 <= paragraph <= len(paragraphs)
                and start >= 0
                and quote
                and paragraphs[paragraph - 1].startswith(quote, start)
            ):
                problems.append(
                    f"{key}: stale anchor at paragraph {paragraph}, offset {start}"
                )
            if anchor["state"] not in states:
                problems.append(f"{key}: unknown anchor state {anchor['state']}")
        for state in subject["states"]:
            if (reference := state.get("reference_item")) is None:
                continue
            if reference in board_items:
                references += 1
            else:
                problems.append(
                    f"{key}/{state['id']}: missing art-book reference {reference}"
                )
    scenes = world.get("scenes", {})
    for scene in order:
        if scene not in scenes:
            problems.append(f"Missing scene in world register: {scene}")
        elif not str(scenes[scene].get("time", "")).strip():
            problems.append(f"{scene}: time of day is not recorded")
    for scene in sorted(scenes.keys() - set(order)):
        problems.append(f"Unexpected scene in world register: {scene}")
    for scene, data in scenes.items():
        for entry in [*data.get("visible", []), *data.get("changes", [])]:
            subject = subjects.get(entry["subject"])
            if subject is None:
                continue
            for field in ("state", "from", "to"):
                if field in entry and state_of(subject, entry[field]) is None:
                    problems.append(
                        f"{scene}: unknown state {entry['subject']}/{entry[field]}"
                    )
    frames, continuity = resolve(world, order)
    problems += continuity
    return {
        "status": "broken_links" if problems else "checked",
        "subjects": len(subjects),
        "states_with_reference": references,
        "scenes": len(scenes),
        "problems": problems,
    }, frames
