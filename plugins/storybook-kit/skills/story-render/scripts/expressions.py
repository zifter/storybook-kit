"""Faces and hands in a scene spec, shared by the prompt composer and the audit.

- `emotion_lines`: the `Emotion: <name> — <emotion>; <body language>` bullets of a
  spec's Must show, resolved to character IDs.
- `family`: the expression family of an emotion label (puzzled, curious and thinking
  draw one face), from story-write/references/expression-families.json.
- `hands_needed`: the visible characters whose hands the spec puts to work (push,
  hold, carry, point ...), in English or Russian.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

FAMILIES = Path(__file__).resolve().parents[2] / "story-write/references/expression-families.json"

# "- Emotion: Lev — proud; chin up, fists on hips" in a spec's ## Must show.
EMOTION = re.compile(
    r"^(?:emotion|эмоция)\s*:\s*(?P<who>[^—–:;]+?)\s*[—–:]\s*(?P<emotion>[^;]+?)\s*(?:;\s*(?P<body>.+))?$",
    re.IGNORECASE,
)
# A word that puts hands to work. English stems, then Russian ones.
HANDS = re.compile(
    r"\b(?:push|pull|hold|held|carr(?:y|ies|ied)|point|catch|caught|grab|grip|wav(?:e|es|ing)\b|clap|throw|threw"
    r"|reach|lift|thread|hug|tug|hand|finger|palm|fist"
    r"|толка|толкн|держ|несёт|нёс|несут|тян|тащ|лов[ия]|хвата|схват|маш[еу]|хлоп|брос|кида|обним|обня"
    r"|рук|ладон|пальц|кулак|указыва|показыва|поднима|подня)",
    re.IGNORECASE,
)
SENTENCE = re.compile(r"[^.!?;\n]+")
DEFAULT_FACE = ("default", "turnaround", "по умолчанию", "разворот", "стандартн")


@lru_cache(maxsize=1)
def family_table():
    """[(stem, family)] longest stems first."""
    data = json.loads(FAMILIES.read_text(encoding="utf-8"))
    pairs = [(stem.lower(), name) for name, stems in data["families"].items() for stem in stems]
    return sorted(pairs, key=lambda pair: -len(pair[0]))


def family(label):
    """The expression family of an emotion label; an unknown label is its own family."""
    text = " ".join(label.lower().replace("-", " ").split())
    words = re.findall(r"[^\W\d_]+", text)
    for stem, name in family_table():
        if any(word.startswith(stem) for word in words):
            return name
    return text


def character_names(register):
    """{lowercase name, alias or ID: character ID}."""
    names = {}
    for character in register.get("characters", []) if isinstance(register, dict) else []:
        if isinstance(character, dict) and character.get("id"):
            for name in [character["id"], character.get("name")] + list(character.get("aliases") or []):
                if isinstance(name, str) and name.strip():
                    names[name.strip().lower()] = character["id"]
    return names


def emotion_lines(bullets, names):
    """{character ID: {"emotion", "body", "line"}} from Must show bullets."""
    found = {}
    for bullet in bullets:
        match = EMOTION.match(bullet)
        if match:
            who = names.get(match["who"].strip().lower(), match["who"].strip())
            found[who] = {"emotion": match["emotion"].strip().lower(), "body": (match["body"] or "").strip(),
                          "line": bullet}
    return found


def mentions(text, character, names):
    """Does the text name this character (by ID, name or alias)? Up to three more letters
    are allowed after the name, for inflected forms (Миша, Мише, Мишей)."""
    lowered = text.lower()
    return any(
        key == character and re.search(r"(?<!\w)" + re.escape(name) + r"\w{0,3}(?!\w)", lowered)
        for name, key in names.items()
    )


def rules_out_default(bullets, character, names):
    """A Must not show bullet names the character and its default or turnaround face."""
    return any(
        mentions(bullet, character, names) and any(word in bullet.lower() for word in DEFAULT_FACE)
        for bullet in bullets
    )


def hands_needed(texts, visible, names):
    """Visible character IDs named in a sentence with a hands word, in visible order."""
    needed = []
    for text in texts:
        line = EMOTION.match((text or "").strip())
        if line:
            # "Emotion: Kid — scared; holding Papa's sleeve": the body language is Kid's.
            who = names.get(line["who"].strip().lower(), line["who"].strip())
            if who in visible and who not in needed and HANDS.search(line["body"] or ""):
                needed.append(who)
            continue
        for sentence in SENTENCE.findall(text or ""):
            if not HANDS.search(sentence):
                continue
            for character in visible:
                if character not in needed and mentions(sentence, character, names):
                    needed.append(character)
    return [character for character in visible if character in needed]
