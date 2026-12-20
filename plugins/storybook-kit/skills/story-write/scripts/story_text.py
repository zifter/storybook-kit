"""Text measurements shared by the story scripts.

Words, sentences, read-aloud time, scenes, names, and the parsers for the brief
and the outline. Standard library only; imported by story_check.py.
"""

import datetime
import difflib
import hashlib
import json
import re
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "references/story-rules.json"

# Read-aloud pace in words per minute: a parent reading a picture book aloud to a
# child of about five, calmly, with page turns and a look at each picture. Calibrated
# on an owner-approved 5-10 minute Russian bedtime story of about 1,070 words; the
# other languages keep the same time for the same story. Estimates: the brief's
# Read-aloud pace (measured with the owner) or --wpm overrides them.
READ_ALOUD_WPM = {
    "en": 130,
    "ru": 105,
    "uk": 105,
    "be": 105,
    "pl": 105,
    "cs": 105,
    "de": 115,
    "fr": 130,
    "es": 135,
    "it": 130,
    "pt": 130,
}
DEFAULT_WPM = 120

# R02 fails only when the word count is more than this share outside the target
# range; inside that margin R25 (a `should` rule) reports the difference.
LENGTH_TOLERANCE = 0.2

# Sentence length limits by the youngest reader age: (age up to, average, maximum).
SENTENCE_LIMITS = ((3, 8, 12), (5, 10, 16), (7, 12, 20), (9, 14, 25), (18, 18, 35))

WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*")
# A sentence ends at . ! ? … followed by a space or the end, or at the full-width
# 。！？ of Chinese and Japanese, which are not followed by a space.
SENTENCE = re.compile(r"\S.*?(?:[.!?…]+[\"'»”’)\]]*(?=\s|$)|[。！？]+[」』”’）)]*|$)", re.DOTALL)
# Languages written without spaces between words: words cannot be counted reliably, so
# length, sentence and refrain rules need a timed reading and the reviewer's verdict.
UNSEGMENTED = {"zh", "ja", "ko", "th", "lo", "km", "my", "bo", "dz"}
UNSEGMENTED_RULES = ("R02", "R03", "R11", "R25")
SCENE_HEADING = re.compile(r"^#{1,6}[ \t]+(S[0-9]+)\b(.*)$")
HEADING = re.compile(r"^#{1,6}[ \t]")
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
QUOTED = re.compile(r"[\"“„«][^\"“”„«»]+[\"”»]")
DASH_LINE = re.compile(r"^[—–-]\s")
VOWELS = set("aeiouyàáâäèéêìíòóôöùúü"
             "аеёиоуыэюяіїєьй")

# BCP 47 language[-Script][-REGION] in canonical case (see catalog.md).
LANGUAGE = re.compile(
    r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?"
    r"(?:-(?:[a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*"
)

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
    "Cast",
    "Likeness",
    "Companions",
    "Franchise requests",
    "Tone",
    "Avoid",
    "Names",
    "Style reference",
)
BRIEF_OPTIONAL = ("Read-aloud pace", "Conditions", "Text", "Profile", "Deferred languages", "Retelling source",
                  "Notes")
# With `Text: supplied` the story already exists: these fields describe it and may be
# left out (the owner's words are kept as they are).
SUPPLIED_OPTIONAL = ("Occasion", "Read-aloud time", "Genre", "Setting", "Plot type", "Companions",
                     "Franchise requests", "Tone")
DEFAULT_PROFILE = "narrative"
# "up to 3 minutes", "no more than 3", "до 3 минут": a ceiling, not a target.
CEILING = re.compile(r"\b(?:up to|at most|no more than|not more than|max(?:imum)?|under|less than|within)\b|≤|<=|"
                     r"не больше|не более|максимум|(?<!\w)до\s*\d", re.IGNORECASE)
CONDITION_NAMES = ("journey", "bedtime", "real-place", "franchise", "retelling")
TEXT_MODES = ("new", "supplied", "adapted")
RETELLING = re.compile(r"retell|fairy[- ]tale retelling|folk tale|пересказ|по мотивам", re.IGNORECASE)
UNKNOWN = {"", "?", "??", "tbd", "todo", "unknown", "ask", "to ask", "not asked", "-", "—"}
# An answer that is still open, in English or Russian ("will ask later", "уточню").
OPEN_ANSWER = re.compile(
    r"\b(?:later|tbd|todo|not (?:yet )?(?:decided|known|asked|sure)|undecided)\b|"
    r"позже|потом|уточн|спрош|не решил|не знаю",
    re.IGNORECASE,
)
NONE = {"none", "no", "n/a", "nothing", "нет", "ничего", "никого"}
LEADING_NONE = re.compile(r"^(?:none|no|n/a|nothing|нет|ничего|никого)(?:$|[\s.,;:!(—–-])", re.IGNORECASE)
MAYBE = re.compile(r"\bmaybe\b|\bperhaps\b|\bpossibly\b|\bmight\b|может быть|возможно|\?", re.IGNORECASE)
BRIEF_FIELD = re.compile(r"^\s*[-*]\s+\*\*(?P<name>[^*]+?):\*\*\s*(?P<value>.*?)\s*$", re.MULTILINE)
BRIEF_STATUS = re.compile(r"^Status:\s*(?P<status>[A-Za-z-]+)(?P<rest>.*)$", re.MULTILINE)
MINUTES = re.compile(r"(\d+(?:[.,]\d+)?)(?:\s*[-–—]\s*(\d+(?:[.,]\d+)?))?\s*(?:min|мин|хв)", re.IGNORECASE)
PACE = re.compile(r"(?:(?P<language>[a-z]{2,3}(?:-[A-Za-z0-9]+)*)\s*[:=]?\s*)?(?P<wpm>\d{2,3})\b")
AGENT_CHOICE = re.compile(r"agent'?s choice|your choice|you choose|на ваш выбор|на выбор агента", re.IGNORECASE)
PHOTOS = re.compile(r"photo|фото", re.IGNORECASE)
GENERIC = re.compile(r"^(?:generic|invented|none|no|нет|обобщ|придуман)", re.IGNORECASE)
AGREED = re.compile(r"agree|told|accepted|knows|согласил|знает|сказали|предупрежд", re.IGNORECASE)

CONDITIONS = {
    "journey": re.compile(
        r"adventure|journey|quest|hike|trip|expedition|walk|поход|"
        r"путешеств|приключ",
        re.IGNORECASE,
    ),
    "bedtime": re.compile(
        r"bedtime|lullaby|sleep|night-time|перед сном|на ночь|\bсон\b|\bсна\b|засыпа|"
        r"колыбел",
        re.IGNORECASE,
    ),
}
# "not a lullaby", "не колыбельная": a negated word does not apply a condition.
NEGATED = re.compile(
    r"\b(?:not|no|never|nor|without)\s+(?:a\s+|an\s+|the\s+)?[\w-]+|"
    r"(?<!\w)(?:не|без|никакой|никакая|никаких)\s+[\w-]+",
    re.IGNORECASE,
)


def wpm_for(language, override=None, paces=None):
    """Words per minute: --wpm, then the brief's Read-aloud pace, then the table."""
    if override:
        return override
    base = (language or "").split("-")[0]
    for key in (language, base, ""):
        if paces and key in paces:
            return paces[key]
    return READ_ALOUD_WPM.get(base, DEFAULT_WPM)


def parse_pace(value):
    """``110`` or ``ru 105, en 130`` -> {"": 110} or {"ru": 105, "en": 130}."""
    paces = {}
    for match in PACE.finditer(value or ""):
        wpm = int(match["wpm"])
        if 40 <= wpm <= 300:
            paces[match["language"] or ""] = wpm
    return paces


def length_band(target_words, tolerance=LENGTH_TOLERANCE, kind="range"):
    """The R02 limits: the range widened by the margin. A ceiling has no lower limit
    and no margin above it."""
    low, high = target_words
    if kind == "ceiling":
        return [0, high]
    return [round(low * (1 - tolerance)), round(high * (1 + tolerance))]


def length_note(count, target_words, wpm):
    """'over by 24 words (about 0.2 min)', or '' inside the range."""
    low, high = target_words
    if count > high:
        return f"over by {count - high} words (about {minutes(count - high, wpm):g} min)"
    if count < low:
        return f"under by {low - count} words (about {minutes(low - count, wpm):g} min)"
    return ""


def words(text):
    return WORD.findall(text)


def word_count(text):
    return len(words(text))


def minutes(count, wpm):
    return round(count / wpm, 1)


def target_words(minutes_range, wpm, kind="range"):
    """Words for a read-aloud time. A ceiling ("up to 3 minutes") targets half to all
    of it; a range or an approximate time targets the range itself."""
    low, high = minutes_range
    if kind == "ceiling":
        return [round(high * wpm / 2), round(high * wpm)]
    return [round(low * wpm), round(high * wpm)]


def is_segmented(language):
    """False for languages written without spaces between words (zh, ja, th, ...)."""
    return (language or "").split("-")[0].lower() not in UNSEGMENTED


def read_aloud_text(line):
    return LINK.sub(r"\1", line).replace("**", "").replace("__", "")


def words_digest(text):
    """SHA-256 of the read-aloud words: title, scene IDs, headings, image descriptions
    and paragraphs. Character links, comments and line wrapping do not change it."""
    book = parse_manuscript(text)
    normal = json.dumps(book, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()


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


STRICT_SCENE = re.compile(r"^## (S[0-9]+) \| ([^|]*\S[^|]*) \| ([^|]*\S[^|]*)$")


def manuscript_problems(text):
    """Structure problems of a scene-based manuscript, with line numbers: a scene heading
    not in the exact form '## S01 | Heading | Image description', a duplicate scene ID,
    a scene without text, or another heading inside the scenes (which approval and the
    edition would treat differently). Empty when the text has no scene headings."""
    text = COMMENT.sub(lambda m: "\n" * m[0].count("\n"), text.lstrip("\ufeff")).replace("\r\n", "\n")
    problems, seen, current, body = [], {}, None, False
    lines = text.split("\n")
    if not any(SCENE_HEADING.match(line) for line in lines):
        return problems
    for number, line in enumerate(lines, 1):
        if SCENE_HEADING.match(line):
            if current is not None and not body:
                problems.append(f"line {current[1]}: scene {current[0]} has no text")
            match = STRICT_SCENE.match(line.rstrip())
            scene = SCENE_HEADING.match(line)[1]
            if not match:
                problems.append(f"line {number}: scene heading must be '## {scene} | Heading | Image description' "
                                f"(found {line.strip()[:60]!r})")
            if scene in seen:
                problems.append(f"line {number}: scene {scene} repeats the heading on line {seen[scene]}")
            seen.setdefault(scene, number)
            current, body = (scene, number), False
        elif HEADING.match(line):
            if current is not None:
                problems.append(f"line {number}: heading {line.strip()[:40]!r} inside scene {current[0]}; "
                                "approval and the edition read it differently: make it a scene or text")
        elif line.strip() and current is not None:
            body = True
    if current is not None and not body:
        problems.append(f"line {current[1]}: scene {current[0]} has no text")
    return problems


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


def calls(scenes, times=3, longest=3):
    """Short calls or sounds the child can join in: a sentence of 1-3 words, such as
    "Glim-glim!", repeated in ``times`` scenes or more."""
    where = {}
    for scene in scenes:
        for paragraph in scene["paragraphs"]:
            for match in SENTENCE.finditer(paragraph):
                tokens = [word.lower() for word in words(match[0])]
                if 1 <= len(tokens) <= longest:
                    where.setdefault(" ".join(tokens), set()).add(scene["id"])
    return sorted(phrase for phrase, found in where.items() if len(found) >= times)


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
    # A refrain returns across scenes: a phrase repeated inside one scene (or in a
    # one-scene book) is not one, as R11 says.
    return sorted(
        phrase
        for phrase, (count, where) in seen.items()
        if count >= times and len(where) >= 2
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
    average = sum(lengths) / len(lengths) if lengths else 0
    return {
        "title": book["title"],
        "language": language,
        "segmented": is_segmented(language),
        "words": total,
        "wpm": pace,
        "minutes": minutes(total, pace),
        # Unrounded values for comparisons; the rounded ones are for display.
        "minutes_exact": total / pace if pace else 0,
        "sentences": len(lengths),
        "average_sentence_words": round(average, 1),
        "average_sentence_words_exact": average,
        "longest_sentence_words": max(lengths, default=0),
        "sentence_limits": limits,
        "sentences_over_maximum": sum(length > limits["maximum"] for length in lengths),
        "dialogue_paragraphs": sum(is_dialogue(p) for p in paragraphs),
        "refrains": refrains(book["scenes"])[:5],
        "calls": calls(book["scenes"])[:5],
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
    average = data.get("average_sentence_words_exact", data["average_sentence_words"])
    return (
        average <= limits["average"]
        and data["sentences_over_maximum"] <= data["sentences"] * 0.05
        and data["longest_sentence_words"] <= limits["maximum"] * 1.5
    )


# Names ---------------------------------------------------------------------


def parse_names(value):
    """``Lev (ru: Лёва); Glim (ru: Глим)`` -> [{"name": "Lev", "ru": "Лёва"}, ...]."""
    names = []
    if not value or is_none(value):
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


OPENERS = set("\"'«“„‘‹([—–-:")


def scene_texts(scene):
    """The image description and the paragraphs of a scene: everything a name can be in."""
    return [text for text in [scene.get("image", "")] + scene["paragraphs"] if text]


def capitalized(texts):
    """Capitalized words with ``initial`` True when they open a sentence or a quote,
    where any word is capitalized."""
    found = []
    for text in texts:
        for sentence in SENTENCE.finditer(text):
            previous = None
            for match in WORD.finditer(sentence[0]):
                word = match[0]
                gap = sentence[0][previous:match.start()] if previous is not None else ""
                initial = previous is None or any(char in OPENERS for char in gap)
                previous = match.end()
                if word[0].isupper():
                    found.append((word, initial))
    return found


def is_form_of_any(token, names, language):
    return any(name_form(token.lower(), name.split()[0].lower(), language) for name in names)


def similar(token, name):
    return len(token) >= 3 and difflib.SequenceMatcher(None, token.lower(), name.lower()).ratio() >= 0.75


def name_report(scenes, names, language, known=()):
    """Where each canonical name occurs per scene, capitalized look-alike variants, and
    recurring names that are not in ``names``.

    A look-alike that only opens sentences and occurs once ("Dead end?" for Dad) is a
    ``possible_variant``, not a variant. ``known`` adds words that are not character
    names but may be capitalized (places from the brief, register aliases).
    """
    canonical = [entry for entry in names if entry]
    occurrences = {entry: [] for entry in canonical}
    tokens = {}
    for scene in scenes:
        every = [word.lower() for text in scene_texts(scene) for word in words(text)]
        for name in canonical:
            first = name.split()[0].lower()
            if any(name_form(token, first, language) for token in every):
                occurrences[name].append(scene["id"])
        for token, initial in capitalized(scene_texts(scene)):
            entry = tokens.setdefault(token, {"scenes": [], "count": 0, "inside": 0})
            entry["count"] += 1
            entry["inside"] += not initial
            if scene["id"] not in entry["scenes"]:
                entry["scenes"].append(scene["id"])
    variants, possible, unlisted = [], [], []
    known_words = [word for text in known for word in words(text) if word[0].isupper()]
    for token, entry in tokens.items():
        if is_form_of_any(token, canonical, language):
            continue
        expected = next((n for n in canonical if n[0].isupper() and similar(token, n)), None)
        if expected:
            certain = entry["inside"] or entry["count"] >= 2
            for scene in entry["scenes"]:
                (variants if certain else possible).append(
                    {"scene": scene, "found": token, "expected": expected})
            continue
        if entry["inside"] and len(token) >= 3 and len(entry["scenes"]) >= 2 and not is_form_of_any(
            token, known_words, language
        ):
            unlisted.append({"name": token, "scenes": entry["scenes"], "count": entry["count"]})
    # A rare spelling of a recurring unlisted name ("Шуршанчик" once, "Шуршунчик" often).
    for rare in list(tokens):
        if is_form_of_any(rare, canonical + known_words, language):
            continue
        for item in unlisted:
            common = item["name"]
            if (rare != common and tokens[rare]["count"] < item["count"]
                    and not name_form(rare.lower(), common.lower(), language) and similar(rare, common)):
                for scene in tokens[rare]["scenes"]:
                    variants.append({"scene": scene, "found": rare, "expected": common})
    order = {scene["id"]: index for index, scene in enumerate(scenes)}
    variants.sort(key=lambda v: (order.get(v["scene"], 0), v["found"]))
    possible.sort(key=lambda v: (order.get(v["scene"], 0), v["found"]))
    unlisted = [u for u in unlisted if not any(v["found"] == u["name"] for v in variants)]
    return {"scenes": occurrences, "variants": variants, "possible_variants": possible, "unlisted": unlisted}


# Brief ---------------------------------------------------------------------


def unknown(value):
    text = (value or "").strip().lower()
    return (
        text in UNKNOWN
        or text.startswith(("?", "tbd", "todo"))
        or bool(re.fullmatch(r"ask(?: the owner| later| again)?\.?", text))
        or bool(OPEN_ANSWER.search(text))
    )


def is_none(value):
    """``none``, ``None.``, ``none (invented trail)``, ``нет, ...``."""
    text = (value or "").strip()
    return text.lower() in NONE or bool(LEADING_NONE.match(text))


def without_negations(text):
    return NEGATED.sub(" ", text or "")


def parse_languages(value):
    head = re.sub(r"\([^)]*\)", "", value or "")
    head = re.split(r"\s[—–-]\s", head)[0]
    return [token for token in re.split(r"[\s,;/]+", head) if token]


def minutes_kind(value):
    """How the owner gave the time: 'ceiling' (up to 3), 'range' (2-3) or 'about' (3)."""
    span = parse_minutes(value)
    if span is None:
        return None
    if CEILING.search(value or ""):
        return "ceiling"
    return "range" if span[0] != span[1] else "about"


def parse_minutes(value):
    match = MINUTES.search(value or "")
    if not match:
        # A bare "2-3" or "4" in the Read-aloud time field means minutes.
        match = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)(?:\s*[-–—]\s*(\d+(?:[.,]\d+)?))?\s*", value or "")
    if not match:
        return None
    if float(match[1].replace(",", ".")) <= 0:
        return None
    low = float(match[1].replace(",", "."))
    high = float(match[2].replace(",", ".")) if match[2] else low
    return [low, high] if low <= high else None


def load_profiles():
    return json.loads(RULES.read_text(encoding="utf-8")).get("profiles", {})


def parse_age(value):
    """The youngest reader's age: ``Mia, 6, and Leo, 3`` -> 3."""
    ages = [int(number) for number in re.findall(r"(?<![\d.])(\d{1,2})(?![\d.])", value or "")]
    ages = [age for age in ages if age <= 18]
    return min(ages) if ages else None


def parse_likeness(value):
    """``generic`` or ``from photos: Mia, Dad; photos: <where they are kept>``."""
    text = (value or "").strip()
    if not text or unknown(text):
        return None
    if GENERIC.match(text) and not PHOTOS.search(text.split(";")[0]):
        return {"from_photos": False, "people": [], "photos": None, "consent": None, "backends": None}
    head, _, rest = text.partition(";")
    people = head.split(":", 1)[1] if ":" in head else ""
    parts = {}
    for part in rest.split(";"):
        key, colon, value = part.partition(":")
        if colon:
            parts[key.strip().lower()] = value.strip()
    return {
        "from_photos": bool(PHOTOS.search(text)),
        "people": [p.strip() for p in re.split(r"[,;]|\band\b|\bи\b", people) if p.strip()],
        "photos": parts.get("photos") or parts.get("фото"),
        "consent": parts.get("consent") or parts.get("согласие"),
        "backends": parts.get("backends") or parts.get("генераторы"),
    }


def likeness_problems(likeness, cast):
    problems = []
    if likeness is None or not likeness["from_photos"]:
        return problems
    if not likeness["people"]:
        problems.append("Likeness: say who is drawn from photos ('from photos: Mia, Dad; photos: ...')")
    if not likeness["photos"]:
        problems.append("Likeness: say where the private photos are kept ('; photos: <place outside the repository>')")
    elif re.match(r"^(?!~|/|[A-Za-z]:|\$)[\w.-]+/", likeness["photos"]) or re.search(
        r"(?:^|/)(?:library|references|artbook|characters)/", likeness["photos"]
    ):
        problems.append("Likeness: keep the private photos outside the book folder and the repository; "
                        "record where they are, not a path inside the book")
    if not likeness.get("consent"):
        problems.append("Likeness: record who may allow the photos to be used and that they agreed "
                        "('; consent: <who agreed>'); stop before using a photo until it is settled")
    if not likeness.get("backends"):
        problems.append("Likeness: record which image generators may receive the photos ('; backends: <names>')")
    lowered = (cast or "").lower()
    for person in likeness["people"]:
        if person.lower() not in lowered:
            problems.append(f"Likeness: {person} is not in the Cast")
    return problems


def section(text, title):
    match = re.search(
        rf"^##\s+{re.escape(title)}\s*$(?P<body>.*?)(?=^##\s|\Z)", text, re.MULTILINE | re.DOTALL | re.IGNORECASE
    )
    return match["body"] if match else None


def parse_brief(text, wpm=None):
    fields = {m["name"].strip(): m["value"] for m in BRIEF_FIELD.finditer(text)}
    status = BRIEF_STATUS.search(text)
    problems = []
    mode = (fields.get("Text") or "new").strip().lower().split()[0] if fields.get("Text") else "new"
    required = [name for name in BRIEF_FIELDS if not (mode == "supplied" and name in SUPPLIED_OPTIONAL)]
    missing = [name for name in required if name not in fields]
    open_fields = [name for name in required if name in fields and unknown(fields[name])]
    problems += [f"missing field: {name}" for name in missing]
    problems += [f"field not answered: {name}" for name in open_fields]
    problems += [f"field not answered: {name}" for name in BRIEF_OPTIONAL
                 if name in fields and name != "Notes" and unknown(fields[name])]
    problems += [f"field not answered: {name}" for name in BRIEF_FIELDS
                 if name not in required and name in fields and unknown(fields[name])
                 and not re.search(r"from the text|из текста|как в тексте", fields[name], re.IGNORECASE)]
    warnings = []
    state = status["status"].lower() if status else None
    if state != "confirmed":
        problems.append("Status is not 'confirmed': confirm the brief with the owner before writing")
    else:
        date = re.search(r"\d{4}-\d{2}-\d{2}", status["rest"])
        try:
            datetime.date.fromisoformat(date[0] if date else "")
        except ValueError:
            problems.append("Status: 'confirmed' needs the date as YYYY-MM-DD, for example 'confirmed 2026-12-20'")
    questions = section(text, "Open questions")
    if questions is None and state == "confirmed":
        problems.append("## Open questions is missing: a confirmed brief keeps it with '- none'")
    open_questions = []
    for line in (questions or "").splitlines():
        item = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(?P<text>.+)$", line)
        if item and not is_none(item["text"]):
            open_questions.append(item["text"].strip())
        elif line.strip() and not item and not is_none(line.strip()):
            open_questions.append(line.strip())
    if open_questions:
        problems.append(f"{len(open_questions)} open question(s) left")
    languages = parse_languages(fields.get("Languages", ""))
    for language in languages:
        if not LANGUAGE.fullmatch(language):
            problems.append(f"Languages: {language!r} is not a BCP 47 tag such as 'en' or 'ru'")
    if len(set(languages)) != len(languages):
        problems.append("Languages: a language is listed twice")
    deferred = parse_languages(fields.get("Deferred languages", "")) if not is_none(
        fields.get("Deferred languages", "")) else []
    for language in deferred:
        if language not in languages[1:]:
            problems.append(f"Deferred languages: {language!r} is not a translation language of the brief")
    if "Languages" in fields and not languages and not unknown(fields["Languages"]):
        problems.append("Languages: no language tag")
    age = parse_age(fields.get("Reader"))
    if "Reader" in fields and not unknown(fields["Reader"]) and age is None:
        problems.append("Reader: no age (for example 'Mia, 6')")
    span = parse_minutes(fields.get("Read-aloud time"))
    kind = minutes_kind(fields.get("Read-aloud time"))
    if "Read-aloud time" in fields and not unknown(fields["Read-aloud time"]) and span is None:
        problems.append("Read-aloud time: expected minutes, for example '5-7 minutes'")
    paces = parse_pace(fields.get("Read-aloud pace"))
    if fields.get("Read-aloud pace") and not paces:
        problems.append("Read-aloud pace: expected words per minute, for example '110' or 'ru 105, en 130'")
    style = fields.get("Style reference", "")
    if AGENT_CHOICE.search(style) and not re.search(r"owner|владел|родител", style, re.IGNORECASE):
        problems.append("Style reference: the agent never chooses the style alone; record the owner's "
                        "reference or 'propose options and ask', or that the owner left the choice to you")
    cast = fields.get("Cast", "")
    if cast and not unknown(cast) and MAYBE.search(cast):
        problems.append("Cast: 'maybe' is not an answer; ask who is in the story and list everyone")
    likeness = parse_likeness(fields.get("Likeness"))
    problems += likeness_problems(likeness, cast)
    franchise = fields.get("Franchise requests", "")
    if franchise and not unknown(franchise) and not is_none(franchise) and not AGREED.search(franchise):
        problems.append("Franchise requests: record that the owner was told about the original creature and agreed")
    profiles = load_profiles()
    profile = (fields.get("Profile") or DEFAULT_PROFILE).strip().lower().split()[0] \
        if fields.get("Profile") and not unknown(fields["Profile"]) else DEFAULT_PROFILE
    if profile not in profiles or profile == "supplied":
        choices = ", ".join(name for name in profiles if name != "supplied")
        problems.append(f"Profile: expected one of {choices} (supplied text is set with 'Text: supplied')")
        profile = DEFAULT_PROFILE
    if mode not in TEXT_MODES:
        problems.append(f"Text: expected one of {', '.join(TEXT_MODES)} (a new story, the owner's supplied text, "
                        "or an adaptation of it)")
    plot_words = fields.get("Plot type", "") + " " + fields.get("Genre", "")
    retelling = fields.get("Retelling source", "")
    if RETELLING.search(without_negations(plot_words)) and (not retelling or unknown(retelling) or is_none(retelling)):
        problems.append("Retelling source: a retelling needs its public-domain source (author, title, year or "
                        "'folk tale'); stop and ask when it is uncertain")
    applies = {"always"}
    plot = without_negations(fields.get("Plot type", "") + " " + fields.get("Genre", ""))
    if CONDITIONS["journey"].search(plot):
        applies.add("journey")
    if CONDITIONS["bedtime"].search(without_negations(fields.get("Occasion", "")) + " " + plot):
        applies.add("bedtime")
    for key, condition in (
        ("Real places", "real-place"),
        ("Franchise requests", "franchise"),
        ("Retelling source", "retelling"),
    ):
        value = fields.get(key, "")
        if value.strip() and not unknown(value) and not is_none(value):
            applies.add(condition)
    inferred = sorted(applies - {"always"})
    if fields.get("Conditions") and not unknown(fields["Conditions"]):
        # The owner-confirmed conditions replace the keyword inference.
        stated = [] if is_none(fields["Conditions"]) else [
            c for c in re.split(r"[\s,;]+", fields["Conditions"].lower()) if c]
        bad = [c for c in stated if c not in CONDITION_NAMES]
        if bad:
            problems.append(f"Conditions: unknown {', '.join(bad)}; use {', '.join(CONDITION_NAMES)} or none")
        applies = {"always", *[c for c in stated if c in CONDITION_NAMES]}
        if sorted(applies - {"always"}) != inferred:
            warnings.append(f"Conditions: the brief's words suggest {', '.join(inferred) or 'none'}; "
                            f"the confirmed Conditions are used")
    else:
        warnings.append(f"Conditions inferred from English and Russian keywords: {', '.join(inferred) or 'none'}; "
                        "confirm them with the owner in a Conditions field when the brief is in another "
                        "language or the inference is wrong")
    targets = {}
    if span:
        for language in languages:
            pace = wpm_for(language, wpm, paces)
            words_range = target_words(span, pace, kind)
            targets[language] = {"wpm": pace, "minutes": span, "minutes_kind": kind, "words": words_range,
                                 "limit": length_band(words_range, kind=kind)}
    return {
        "status": state,
        "fields": fields,
        "missing": missing,
        "unanswered": open_fields,
        "open_questions": open_questions,
        "reader_age": age,
        "languages": languages,
        "read_aloud_minutes": span,
        "read_aloud_kind": kind,
        "targets": targets,
        "names": parse_names(fields.get("Names")),
        "paces": paces,
        "likeness": likeness,
        "text_mode": mode,
        "profile": profile,
        "deferred_languages": deferred,
        "applies": sorted(applies),
        "problems": problems,
        "warnings": warnings,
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
    cover = None
    for number, row in enumerate(rows, 1):
        scene = row.get("scene", "")
        if scene.lower() in ("cover", "обложка"):
            cover = {"page": row.get(page, ""), "beat": row.get("beat", ""),
                     "visible_action": row.get("visible action", "")}
            continue
        if not re.fullmatch(r"S[0-9]+", scene):
            problems.append(f"row {number} (scene {scene!r}): scene must be an ID such as S01, or 'Cover'")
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
    return {"rows": result, "cover": cover, "problems": problems}


# Setting research ----------------------------------------------------------

SETTING_SECTIONS = ("Place", "Terrain", "Plants", "Landmarks", "Animals", "Light", "Not here")


def parse_setting(text):
    """Check a references/setting-vNN.md: every section, a source, a 'Not here' list."""
    found = {}
    for name in SETTING_SECTIONS:
        field = re.search(rf"^\s*[-*]\s+\*\*{re.escape(name)}[^*]*?:\*\*\s*(?P<value>.*)$", text,
                          re.MULTILINE | re.IGNORECASE)
        body = section(text, name) if field is None else field["value"]
        found[name] = (body or "").strip()
    problems = [f"missing section: {name}" for name, value in found.items() if not value]
    sources = section(text, "Sources") or ""
    count = len([line for line in sources.splitlines() if line.strip().startswith(("-", "*"))])
    if not count:
        problems.append("## Sources lists no source (a title and URL, or \"owner's photo\")")
    if section(text, "Use in the story") is None:
        problems.append("missing section: ## Use in the story")
    return {"sections": sorted(n for n, v in found.items() if v), "sources": count,
            "problems": problems, "ok": not problems}


def load_rules():
    return json.loads(RULES.read_text(encoding="utf-8"))["rules"]
