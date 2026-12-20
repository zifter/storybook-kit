"""Text measurements shared by the story scripts.

Words, sentences, read-aloud time, scenes, names, and the parsers for the brief
and the outline. Standard library only; imported by story_check.py.
"""

import difflib
import json
import re
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "references/story-rules.json"

# Read-aloud pace to a child, in words per minute: a slow, expressive reading with
# pauses for pictures. Estimates; every command accepts --wpm to override them.
READ_ALOUD_WPM = {
    "en": 110,
    "ru": 90,
    "uk": 90,
    "be": 90,
    "pl": 90,
    "cs": 90,
    "de": 95,
    "fr": 110,
    "es": 115,
    "it": 110,
    "pt": 110,
}
DEFAULT_WPM = 100

# Sentence length limits by the youngest reader age: (age up to, average, maximum).
SENTENCE_LIMITS = ((3, 8, 12), (5, 10, 16), (7, 12, 20), (9, 14, 25), (18, 18, 35))

WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*")
SENTENCE = re.compile(r"\S.*?(?:[.!?…]+[\"'»”’)\]]*(?=\s|$)|$)", re.DOTALL)
SCENE_HEADING = re.compile(r"^#{1,6}[ \t]+(S[0-9]+)\b(.*)$")
HEADING = re.compile(r"^#{1,6}[ \t]")
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
QUOTED = re.compile(r"[\"“„«][^\"“”„«»]+[\"”»]")
DASH_LINE = re.compile(r"^[—–-]\s")
VOWELS = set("aeiouyàáâäèéêìíòóôöùúü"
             "аеёиоуыэюяіїєьй")

# BCP 47 language[-Script][-REGION] in canonical case (see catalog.md).
LANGUAGE = re.compile(r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?")

BRIEF_FIELDS = (
    "Reader",
    "Occasion",
    "Read-aloud time",
    "Languages",
    "Genre",
    "Setting",
    "Plot type",
    "Real places",
    "Real people",
    "Companions",
    "Franchise requests",
    "Tone",
    "Avoid",
    "Names",
    "Style reference",
)
BRIEF_OPTIONAL = ("Retelling source", "Notes")
UNKNOWN = {"", "?", "??", "tbd", "todo", "unknown", "ask", "to ask", "not asked", "-", "—"}
NONE = {"none", "no", "n/a", "nothing", "нет"}
BRIEF_FIELD = re.compile(r"^\s*[-*]\s+\*\*(?P<name>[^*]+?):\*\*\s*(?P<value>.*?)\s*$", re.MULTILINE)
BRIEF_STATUS = re.compile(r"^Status:\s*(?P<status>[A-Za-z-]+)(?P<rest>.*)$", re.MULTILINE)
MINUTES = re.compile(r"(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*min")

CONDITIONS = {
    "journey": re.compile(
        r"adventure|journey|quest|hike|trip|expedition|walk|поход|"
        r"путешеств|приключ",
        re.IGNORECASE,
    ),
    "bedtime": re.compile(
        r"bedtime|lullaby|sleep|перед сном|"
        r"колыбел",
        re.IGNORECASE,
    ),
}


def wpm_for(language, override=None):
    if override:
        return override
    return READ_ALOUD_WPM.get((language or "").split("-")[0], DEFAULT_WPM)


def words(text):
    return WORD.findall(text)


def word_count(text):
    return len(words(text))


def minutes(count, wpm):
    return round(count / wpm, 1)


def target_words(minutes_range, wpm):
    low, high = minutes_range
    return [round(low * wpm), round(high * wpm)]


def read_aloud_text(line):
    return LINK.sub(r"\1", line).replace("**", "").replace("__", "")


def parse_manuscript(text):
    """Split a manuscript into a title and scenes of read-aloud paragraphs.

    Headings are not counted as read-aloud text. A manuscript without scene
    headings is one scene with the ID ``""``.
    """
    text = COMMENT.sub("", text.lstrip("﻿"))
    title = None
    scenes = []
    current = None
    paragraph = []

    def flush():
        if paragraph and current is not None:
            current["paragraphs"].append(read_aloud_text(" ".join(paragraph)).strip())
        paragraph.clear()

    for line in text.splitlines():
        if heading := SCENE_HEADING.match(line):
            flush()
            parts = [part.strip() for part in heading[2].split("|")]
            current = {
                "id": heading[1],
                "heading": parts[1] if len(parts) > 1 else "",
                "image": parts[2] if len(parts) > 2 else "",
                "paragraphs": [],
            }
            scenes.append(current)
        elif HEADING.match(line):
            flush()
            if title is None and line.startswith("# "):
                title = line[2:].strip()
        elif not line.strip():
            flush()
        else:
            if current is None:
                current = {"id": "", "heading": "", "image": "", "paragraphs": []}
                scenes.append(current)
            paragraph.append(line.strip())
    flush()
    return {"title": title, "scenes": scenes}


def sentences(paragraphs):
    found = []
    for paragraph in paragraphs:
        for match in SENTENCE.finditer(paragraph):
            count = word_count(match[0])
            if count:
                found.append(count)
    return found


def is_dialogue(paragraph):
    return bool(QUOTED.search(paragraph) or DASH_LINE.match(paragraph))


def refrains(scenes, times=3, shortest=4, longest=10):
    """The longest phrases of 4+ words repeated ``times`` or more, in two scenes or more."""
    found = []
    for size in range(longest, shortest - 1, -1):
        for phrase in repeated(scenes, size, times):
            if not any(f" {phrase} " in f" {longer} " for longer in found):
                found.append(phrase)
    return found


def repeated(scenes, size, times):
    seen = {}
    for scene in scenes:
        for paragraph in scene["paragraphs"]:
            tokens = [word.lower() for word in words(paragraph)]
            for start in range(len(tokens) - size + 1):
                phrase = " ".join(tokens[start:start + size])
                count, where = seen.get(phrase, (0, set()))
                seen[phrase] = (count + 1, where | {scene["id"]})
    several = len(scenes) > 1
    return sorted(
        phrase
        for phrase, (count, where) in seen.items()
        if count >= times and (len(where) >= 2 or not several)
    )


def sentence_limits(age):
    for top, average, longest in SENTENCE_LIMITS:
        if age is None or age <= top:
            return {"average": average, "maximum": longest}
    return {"average": SENTENCE_LIMITS[-1][1], "maximum": SENTENCE_LIMITS[-1][2]}


def stats(text, language, age=None, wpm=None):
    book = parse_manuscript(text)
    pace = wpm_for(language, wpm)
    paragraphs = [p for scene in book["scenes"] for p in scene["paragraphs"]]
    lengths = sentences(paragraphs)
    limits = sentence_limits(age)
    total = sum(word_count(p) for p in paragraphs)
    return {
        "title": book["title"],
        "language": language,
        "words": total,
        "wpm": pace,
        "minutes": minutes(total, pace),
        "sentences": len(lengths),
        "average_sentence_words": round(sum(lengths) / len(lengths), 1) if lengths else 0,
        "longest_sentence_words": max(lengths, default=0),
        "sentence_limits": limits,
        "sentences_over_maximum": sum(length > limits["maximum"] for length in lengths),
        "dialogue_paragraphs": sum(is_dialogue(p) for p in paragraphs),
        "refrains": refrains(book["scenes"])[:5],
        "scenes": [
            {
                "id": scene["id"],
                "heading": scene["heading"],
                "image": scene["image"],
                "words": sum(word_count(p) for p in scene["paragraphs"]),
            }
            for scene in book["scenes"]
        ],
    }


def sentences_ok(data):
    """Average within the band; at most 5% of sentences over the maximum, none over 1.5 times it."""
    limits = data["sentence_limits"]
    return (
        data["average_sentence_words"] <= limits["average"]
        and data["sentences_over_maximum"] <= data["sentences"] * 0.05
        and data["longest_sentence_words"] <= limits["maximum"] * 1.5
    )


# Names ---------------------------------------------------------------------


def parse_names(value):
    """``Lev (ru: Лёва); Glim (ru: Глим)`` -> [{"name": "Lev", "ru": "Лёва"}, ...]."""
    names = []
    if not value or value.strip().lower() in NONE:
        return names
    for part in value.split(";"):
        match = re.fullmatch(r"\s*(?P<name>[^()]+?)\s*(?:\((?P<forms>[^)]*)\))?\s*", part)
        if not match or not match["name"].strip():
            continue
        entry = {"name": match["name"].strip()}
        for form in (match["forms"] or "").split(","):
            if ":" in form:
                language, name = form.split(":", 1)
                if language.strip() and name.strip():
                    entry[language.strip()] = name.strip()
        names.append(entry)
    return names


def name_form(token, name, language):
    """True when ``token`` is ``name`` or an inflected or possessive form of it."""
    if token == name:
        return True
    for suffix in ("'s", "’s", "s'", "s’"):
        if token == name + suffix:
            return True
    if (language or "").split("-")[0] == "en" or " " in name:
        return False
    stem = name[:-1] if len(name) > 3 and name[-1].lower() in VOWELS else name
    rest = token[len(stem):]
    return token.startswith(stem) and len(rest) <= 3 and (not rest or rest[0].lower() in VOWELS)


def capitalized(paragraphs):
    found = []
    for paragraph in paragraphs:
        for word in words(paragraph):
            if word[0].isupper():
                found.append(word)
    return found


def name_report(scenes, names, language):
    """Where each canonical name occurs per scene, and capitalized look-alike variants."""
    canonical = [entry for entry in names if entry]
    occurrences = {entry: [] for entry in canonical}
    variants = []
    for scene in scenes:
        every = [word.lower() for p in scene["paragraphs"] for word in words(p)]
        for name in canonical:
            first = name.split()[0].lower()
            if any(name_form(token, first, language) for token in every):
                occurrences[name].append(scene["id"])
        for token in capitalized(scene["paragraphs"]):
            if any(name_form(token.lower(), n.split()[0].lower(), language) for n in canonical):
                continue
            for name in canonical:
                if not name[0].isupper():
                    continue
                ratio = difflib.SequenceMatcher(None, token.lower(), name.lower()).ratio()
                if len(token) >= 3 and ratio >= 0.75:
                    variants.append({"scene": scene["id"], "found": token, "expected": name})
    unique = []
    for variant in variants:
        if variant not in unique:
            unique.append(variant)
    return {"scenes": occurrences, "variants": unique}


# Brief ---------------------------------------------------------------------


def unknown(value):
    text = (value or "").strip().lower()
    return text in UNKNOWN or text.startswith(("?", "tbd", "todo", "ask "))


def parse_languages(value):
    head = re.sub(r"\([^)]*\)", "", value or "")
    head = re.split(r"\s[—–-]\s", head)[0]
    return [token for token in re.split(r"[\s,;/]+", head) if token]


def parse_minutes(value):
    match = MINUTES.search(value or "")
    if not match:
        return None
    low = float(match[1])
    high = float(match[2]) if match[2] else low
    return [low, high] if low <= high else None


def parse_age(value):
    match = re.search(r"\b(\d{1,2})\b", value or "")
    return int(match[1]) if match and int(match[1]) <= 18 else None


def section(text, title):
    match = re.search(
        rf"^##\s+{re.escape(title)}\s*$(?P<body>.*?)(?=^##\s|\Z)", text, re.MULTILINE | re.DOTALL | re.IGNORECASE
    )
    return match["body"] if match else None


def parse_brief(text, wpm=None):
    fields = {m["name"].strip(): m["value"] for m in BRIEF_FIELD.finditer(text)}
    status = BRIEF_STATUS.search(text)
    problems = []
    missing = [name for name in BRIEF_FIELDS if name not in fields]
    open_fields = [name for name in BRIEF_FIELDS if name in fields and unknown(fields[name])]
    problems += [f"missing field: {name}" for name in missing]
    problems += [f"field not answered: {name}" for name in open_fields]
    state = status["status"].lower() if status else None
    if state != "confirmed":
        problems.append("Status is not 'confirmed': confirm the brief with the owner before writing")
    questions = section(text, "Open questions")
    open_questions = [
        line.strip()[1:].strip()
        for line in (questions or "").splitlines()
        if line.strip().startswith(("-", "*")) and line.strip()[1:].strip().lower() not in NONE
    ]
    if open_questions:
        problems.append(f"{len(open_questions)} open question(s) left")
    languages = parse_languages(fields.get("Languages", ""))
    for language in languages:
        if not LANGUAGE.fullmatch(language):
            problems.append(f"Languages: {language!r} is not a BCP 47 tag such as 'en' or 'ru'")
    if "Languages" in fields and not languages and not unknown(fields["Languages"]):
        problems.append("Languages: no language tag")
    age = parse_age(fields.get("Reader"))
    if "Reader" in fields and not unknown(fields["Reader"]) and age is None:
        problems.append("Reader: no age (for example 'Mia, 6')")
    span = parse_minutes(fields.get("Read-aloud time"))
    if "Read-aloud time" in fields and not unknown(fields["Read-aloud time"]) and span is None:
        problems.append("Read-aloud time: expected minutes, for example '5-7 minutes'")
    applies = {"always"}
    plot = fields.get("Plot type", "") + " " + fields.get("Genre", "")
    if CONDITIONS["journey"].search(plot):
        applies.add("journey")
    if CONDITIONS["bedtime"].search(fields.get("Occasion", "") + " " + plot):
        applies.add("bedtime")
    for key, condition in (
        ("Real places", "real-place"),
        ("Franchise requests", "franchise"),
        ("Retelling source", "retelling"),
    ):
        value = fields.get(key, "")
        if value.strip() and not unknown(value) and value.strip().lower() not in NONE:
            applies.add(condition)
    targets = {}
    if span:
        for language in languages:
            pace = wpm_for(language, wpm)
            targets[language] = {"wpm": pace, "minutes": span, "words": target_words(span, pace)}
    return {
        "status": state,
        "fields": fields,
        "missing": missing,
        "unanswered": open_fields,
        "open_questions": open_questions,
        "reader_age": age,
        "languages": languages,
        "read_aloud_minutes": span,
        "targets": targets,
        "names": parse_names(fields.get("Names")),
        "applies": sorted(applies),
        "problems": problems,
        "ok": not problems,
    }


# Outline -------------------------------------------------------------------


def parse_outline(text):
    """Read the beat-sheet table: Scene, Spread (or Page), Beat, Visible action, Words."""
    rows = []
    header = None
    problems = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if header and rows:
                break
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells if cell):
            continue
        if header is None:
            header = [cell.lower() for cell in cells]
            continue
        rows.append(dict(zip(header, cells)))
    if header is None:
        return {"rows": [], "problems": ["no beat-sheet table"]}
    page = "spread" if "spread" in header else "page" if "page" in header else None
    for column in ("scene", "beat", "visible action", "words"):
        if column not in header:
            problems.append(f"beat sheet has no '{column}' column")
    if page is None:
        problems.append("beat sheet has no 'spread' or 'page' column")
    if problems:
        return {"rows": [], "problems": problems}
    seen = set()
    result = []
    for row in rows:
        scene = row.get("scene", "")
        if not re.fullmatch(r"S[0-9]+", scene):
            problems.append(f"row {row}: scene must be an ID such as S01")
            continue
        if scene in seen:
            problems.append(f"{scene}: listed twice")
        seen.add(scene)
        budget = row.get("words", "")
        if not budget.isdigit():
            problems.append(f"{scene}: words must be a whole number")
            budget = "0"
        for column in ("beat", "visible action", page):
            if not row.get(column):
                problems.append(f"{scene}: empty '{column}'")
        result.append(
            {
                "scene": scene,
                "page": row.get(page, ""),
                "beat": row.get("beat", ""),
                "visible_action": row.get("visible action", ""),
                "words": int(budget),
            }
        )
    return {"rows": result, "problems": problems}


def load_rules():
    return json.loads(RULES.read_text(encoding="utf-8"))["rules"]
