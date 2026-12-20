"""A synthetic Storybook Kit library for Studio tests and screenshots.

Everything here is invented: the book, its people and its pictures (flat coloured
PNGs drawn in code). Run it to make a library to open in Studio:

    python3 tests/studio/fixture_library.py /tmp/studio-fixtures
    uv run plugins/storybook-kit/studio/studio.py --library /tmp/studio-fixtures

The book "lantern-bay" is in English with a Russian translation. Its built edition
(editions/v01, separate image files) was made from manuscript v02; the current text
is v03, which changes S01 and S03, so Studio must report two differing scenes. The
owner approved v02 only, the cast approval misses the expression sheet, S01 has two
succeeded attempts and a failed one, S03 has a selected image without a receipt, and
the contact sheet is a single image. "quiet-owl" is a draft with no edition.
"""

import hashlib
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "plugins/storybook-kit/skills"
sys.path.insert(0, str(SKILLS / "story-write/scripts"))

from story_text import words_digest  # noqa: E402

BOOK = "lantern-bay"
DRAFT = "quiet-owl"


def png(width: int, height: int, background, shapes=()) -> bytes:
    """A PNG with a flat background and filled rectangles (x, y, w, h, colour)."""
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            colour = background
            for left, top, w, h, fill in shapes:
                if left <= x < left + w and top <= y < top + h:
                    colour = fill
            row.extend(colour)
        rows.append(bytes(row))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(b"".join(rows), 6))
        + chunk(b"IEND", b"")
    )


SKY, SAND, SEA, NIGHT = (186, 214, 222), (231, 214, 170), (64, 120, 150), (40, 52, 82)
RED, YELLOW, GREEN, ORANGE = (196, 72, 60), (240, 196, 70), (80, 140, 96), (226, 132, 64)


def scene(background, accent, lamp=YELLOW, width=360, height=240) -> bytes:
    return png(
        width,
        height,
        background,
        [
            (0, height * 2 // 3, width, height // 3, SAND),
            (width // 5, height // 3, 40, height // 3, accent),
            (width * 3 // 5, height // 4, 22, 22, lamp),
        ],
    )


def figure_sheet(colour, poses=4, width=360, height=200) -> bytes:
    step = width // poses
    return png(
        width,
        height,
        (246, 242, 232),
        [(i * step + step // 3, 40 + (i % 2) * 10, step // 3, 120, colour) for i in range(poses)],
    )


def lineup() -> bytes:
    return png(
        360,
        220,
        (246, 242, 232),
        [
            (60, 60, 50, 140, RED),  # Mira
            (170, 150, 60, 50, ORANGE),  # Pip the crab
            (270, 20, 50, 180, SEA),  # the lighthouse keeper
            (0, 200, 360, 2, (40, 40, 40)),
        ],
    )


def write(path: Path, content) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, (dict, list)):
        content = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    return path


def store(book: Path, data: bytes) -> dict:
    digest = hashlib.sha256(data).hexdigest()
    path = write(book / "assets/images" / f"{digest}.png", data)
    return {"path": path.relative_to(book).as_posix(), "sha256": digest}


MANUSCRIPT = {
    "v01": (
        "# The Lantern of Lantern Bay\nWritten by the fixture.\n\n"
        "## S01 | The dark harbour | Mira at the harbour wall at dusk\n\n"
        "The lighthouse lamp went out on a windy night.\n\n"
        "## S02 | Pip | A small orange crab under a lantern\n\n"
        "Pip the crab knew a secret path.\n\n"
        "## S03 | The climb | Mira and Pip on the lighthouse stairs\n\n"
        "They climbed one hundred steps.\n"
    ),
    "v02": (
        "# The Lantern of Lantern Bay\nWritten by the fixture.\n\n"
        "## S01 | The dark harbour | Mira at the harbour wall at dusk\n\n"
        "The lighthouse lamp went out on a windy night. Dad carried the [map](../characters/mira/default.md).\n\n"
        "Mira held her yellow lantern up high.\n\n"
        "## S02 | Pip | A small orange crab under a lantern\n\n"
        "Pip the crab knew a secret path along the rocks.\n\n"
        "## S03 | The climb | Mira and Pip on the lighthouse stairs\n\n"
        "They climbed one hundred steps and counted every one.\n"
    ),
    "v03": (
        "# The Lantern of Lantern Bay\nWritten by the fixture.\n\n"
        "## S01 | The dark harbour | Mira at the harbour wall at dusk\n\n"
        "The lighthouse lamp went out on a windy night. Mum folded the map into her pocket.\n\n"
        "Mira held her yellow lantern up high.\n\n"
        "## S02 | Pip | A small orange crab under a lantern\n\n"
        "Pip the crab knew a secret path along the rocks.\n\n"
        "## S03 | The climb | Mira and Pip on the lighthouse stairs\n\n"
        "They climbed one hundred and one steps and counted every one.\n\n"
        "At the top, the keeper was waiting.\n"
    ),
}
TRANSLATION = {
    "v01": (
        "# Фонарь бухты Фонарей\nТекст фикстуры.\n\n"
        "## S01 | Тёмная гавань | Мира у стены гавани в сумерках\n\n"
        "В ветреную ночь погас маяк. Папа нёс карту.\n\n"
        "Мира подняла жёлтый фонарь.\n\n"
        "## S02 | Пип | Маленький оранжевый краб под фонарём\n\n"
        "Краб Пип знал тайную тропу вдоль скал.\n\n"
        "## S03 | Подъём | Мира и Пип на лестнице маяка\n\n"
        "Они поднялись на сто ступенек и сосчитали каждую.\n"
    ),
    "v02": (
        "# Фонарь бухты Фонарей\nТекст фикстуры.\n\n"
        "## S01 | Тёмная гавань | Мира у стены гавани в сумерках\n\n"
        "В ветреную ночь погас маяк. Мама сложила карту в карман.\n\n"
        "Мира подняла жёлтый фонарь.\n\n"
        "## S02 | Пип | Маленький оранжевый краб под фонарём\n\n"
        "Краб Пип знал тайную тропу вдоль скал.\n\n"
        "## S03 | Подъём | Мира и Пип на лестнице маяка\n\n"
        "Они поднялись на сто одну ступеньку и сосчитали каждую.\n\n"
        "Наверху их ждал смотритель.\n"
    ),
}


def receipt(book: Path, scene_id: str, number: int, status: str, image: bytes | None, **extra):
    job = scene_id.lower()
    version = f"v{number:02d}"
    prompt = write(
        book / f"scenes/{scene_id}/attempts/{version}/prompt.md",
        f"# {scene_id} prompt {version}\n\nWatercolour, dusk light, keep Mira's red coat.\n",
    )
    checks = write(
        book / f"scenes/{scene_id}/attempts/{version}/checks.json",
        {"schema_version": 1, "ok": status == "succeeded", "checks": ["cast approved"]},
    )
    data = {
        "schema_version": 1,
        "fingerprint": "f" * 64,
        "generator": "fixture-gen",
        "backend": "fixture",
        "settings": {"size": "360x240"},
        "prompt": prompt.relative_to(book).as_posix(),
        "prompt_sha256": hashlib.sha256(prompt.read_bytes()).hexdigest(),
        "checks": checks.relative_to(book).as_posix(),
        "inputs": [
            {"role": "character", "id": "mira", "path": "artbook/characters/mira-v02.png"},
            {"role": "style", "id": "watercolor", "path": "artbook/styles/watercolor.png"},
        ],
        "style_used": {"id": "watercolor", "revision": "v02"},
        "status": status,
        "created_at": f"2026-12-0{number}T10:00:00+00:00",
        **extra,
    }
    if image is not None:
        data["result"] = store(book, image)
    write(book / f"renders/{job}/attempts/{version}.json", data)
    return data


def build_edition(book: Path, output: str) -> None:
    subprocess.run(
        [
            sys.executable,
            "-B",
            str(SKILLS / "story-review/scripts/build_edition.py"),
            str(book),
            "--external-assets",
            "--output",
            str(book / output),
        ],
        check=True,
        capture_output=True,
    )


def make_book(root: Path) -> Path:
    book = root / BOOK
    for version, text in MANUSCRIPT.items():
        write(book / f"manuscript/{version}.md", text)
    for version, text in TRANSLATION.items():
        write(book / f"manuscript/{version}.ru.md", text)
    write(
        book / "brief/v01.md",
        "# Brief v01\n\nStatus: confirmed 2026-12-01\n\n"
        "- **Reader:** a child of 5\n"
        "- **Occasion:** bedtime read-aloud by a parent\n"
        "- **Read-aloud time:** 1-2 minutes\n"
        "- **Languages:** en, ru (en is primary)\n"
        "- **Genre:** adventure\n"
        "- **Setting:** an invented harbour town\n"
        "- **Plot type:** small quest, calm landing\n"
        "- **Real places:** none\n"
        "- **Real people:** none\n"
        "- **Cast:** Mira (7, the hero); Pip (a crab); the lighthouse keeper\n"
        "- **Likeness:** generic characters\n"
        "- **Companions:** Pip the crab\n"
        "- **Franchise requests:** none\n"
        "- **Tone:** warm, brave\n"
        "- **Avoid:** storms at sea\n"
        "- **Names:** Mira (ru: Мира); Pip (ru: Пип)\n"
        "- **Style reference:** propose options and ask\n"
        "- **Retelling source:** none\n\n## Open questions\n\n- none\n",
    )
    write(book / "characters/mira/default.md", "# Mira\n\nSeven years old, red raincoat.\n")
    write(book / "characters/mira/raincoat.md", "# Mira in the rain\n\nHood up, lantern lit.\n")
    write(book / "characters/pip/default.md", "# Pip\n\nA small orange crab.\n")
    write(
        book / "characters/index.json",
        {
            "schema_version": 1,
            "manuscript": "manuscript/v03.md",
            "source_manuscript": "manuscript/v03.md",
            "scenes": {
                "S01": {"visible": [{"character": "mira", "state": "default"}]},
                "S02": {"visible": [{"character": "pip", "state": "default"}]},
                "S03": {
                    "visible": [
                        {"character": "mira", "state": "raincoat"},
                        {"character": "pip", "state": "default"},
                    ]
                },
            },
            "characters": [
                {
                    "id": "mira",
                    "name": "Mira",
                    "description": "A girl who is not afraid of the dark.",
                    "states": [
                        {"id": "default", "description": "Red raincoat", "reference_item": "mira"},
                        {"id": "raincoat", "description": "Hood up in the rain", "reference_item": "mira"},
                    ],
                },
                {
                    "id": "pip",
                    "name": "Pip",
                    "description": "An orange crab with a secret path.",
                    "states": [{"id": "default", "description": "Orange crab", "reference_item": "pip"}],
                },
            ],
        },
    )
    images = {
        "artbook/styles/watercolor.png": scene(SKY, SEA),
        "artbook/styles/ink.png": scene((230, 230, 230), NIGHT, lamp=(30, 30, 30)),
        "artbook/characters/mira-v01.png": figure_sheet((150, 60, 60)),
        "artbook/characters/mira-v02.png": figure_sheet(RED),
        "artbook/characters/mira-expressions.png": figure_sheet(RED, poses=8),
        "artbook/characters/pip.png": figure_sheet(ORANGE),
        "artbook/lineup.png": lineup(),
        "artbook/studies/s02.png": scene(SKY, ORANGE),
    }
    for path, data in images.items():
        write(book / path, data)
    items_v01 = [
        {"id": "watercolor", "kind": "style", "title": "Soft watercolour", "image": "artbook/styles/watercolor.png"},
        {"id": "mira", "kind": "character", "title": "Mira · turnaround", "image": "artbook/characters/mira-v01.png", "style": "watercolor"},
    ]
    write(book / "artbook/board-v01.json", {"schema_version": 1, "version": "v01", "items": items_v01})
    write(
        book / "artbook/reviews/v01.json",
        {
            "board_version": "v01",
            "selected_style": "watercolor",
            "comments": [
                {
                    "id": "00000000-0000-4000-8000-000000000001",
                    "item_id": "mira",
                    "text": "Make the raincoat brighter and the boots taller.",
                    "created_at": "2026-12-02T09:00:00+00:00",
                }
            ],
        },
    )
    write(
        book / "artbook/board-v02.json",
        {
            "schema_version": 1,
            "version": "v02",
            "items": [
                {"id": "watercolor", "kind": "style", "revision": "v02", "title": "Soft watercolour", "image": "artbook/styles/watercolor.png", "caption": "Wet edges, dusk palette."},
                {"id": "ink", "kind": "style", "title": "Ink and wash", "image": "artbook/styles/ink.png"},
                {"id": "mira", "kind": "character", "revision": "v02", "title": "Mira · turnaround", "image": "artbook/characters/mira-v02.png", "style": "watercolor"},
                {"id": "mira-expressions", "kind": "character", "title": "Mira · expressions", "image": "artbook/characters/mira-expressions.png", "style": "watercolor"},
                {"id": "pip", "kind": "character", "title": "Pip · turnaround", "image": "artbook/characters/pip.png", "style": "watercolor"},
                {"id": "lineup", "kind": "scene", "title": "Height line-up", "image": "artbook/lineup.png", "style": "watercolor"},
                {"id": "s02", "kind": "scene", "title": "S02 · Pip under the lantern", "image": "artbook/studies/s02.png", "style": "watercolor"},
            ],
        },
    )
    write(
        book / "artbook/reviews/v02.json",
        {"board_version": "v02", "selected_style": "watercolor", "comments": []},
    )
    write(book / "artbook/v01.md", "# Art direction\n\nDusk palette, soft edges, warm lamp light.\n")
    for scene_id in ("S01", "S02", "S03"):
        write(
            book / f"scenes/{scene_id}/spec-v01.md",
            f"# {scene_id} spec\n\nMade for manuscript v02.\n\n## Must show\n\n"
            "- Mira in her red raincoat\n- The yellow lantern\n\n## Avoid\n\n- Daylight\n",
        )
    first = receipt(book, "S01", 1, "succeeded", scene(NIGHT, RED))
    receipt(book, "S01", 2, "succeeded", scene(NIGHT, RED, lamp=(255, 240, 150)))
    receipt(book, "S01", 3, "failed", None, error="The generator refused: the lamp was missing.")
    second = receipt(book, "S02", 1, "succeeded", scene(SKY, ORANGE))
    loose = store(book, scene(SEA, RED))  # S03: selected without a receipt
    write(
        book / "artbook/render-inventory.json",
        {
            "schema_version": 1,
            "assets": [
                {"id": "s01", "kind": "scene", "selected": {"image": first["result"]["path"], "attempt": "renders/s01/attempts/v01.json"}},
                {"id": "s02", "kind": "scene", "selected": {"image": second["result"]["path"], "attempt": "renders/s02/attempts/v01.json"}},
                {"id": "s03", "kind": "scene", "selected": {"image": loose["path"]}},
            ],
        },
    )
    write(book / "editions/contact-sheet.png", png(480, 160, (246, 242, 232), [(20 + i * 150, 20, 130, 120, c) for i, c in enumerate((RED, ORANGE, SEA))]))
    write(
        book / "editions/contact-sheet.html",
        '<meta charset=utf-8><title>The Lantern of Lantern Bay</title>'
        '<img style="max-width:100%" alt="3" src="contact-sheet.png">',
    )
    write(book / "cover.png", scene(NIGHT, RED, width=300, height=400))
    project = {
        "schema_version": 1,
        "id": BOOK,
        "title": "The Lantern of Lantern Bay",
        "language": "en",
        "artifacts": {
            "brief": "brief/v01.md",
            "manuscript": "manuscript/v02.md",
            "characters": "characters/index.json",
            "artbook": "artbook/v01.md",
            "artbook_board": "artbook/board-v02.json",
            "render_inventory": "artbook/render-inventory.json",
            "contact_sheet": "editions/contact-sheet.html",
            "cover": "cover.png",
        },
        "translations": [
            {"language": "ru", "title": "Фонарь бухты Фонарей", "manuscript": "manuscript/v01.ru.md"}
        ],
    }
    write(book / "project.json", project)
    build_edition(book, "editions/v01")
    project["artifacts"]["manuscript"] = "manuscript/v03.md"
    project["artifacts"]["edition"] = "editions/v01/edition.json"
    project["translations"][0].update(
        manuscript="manuscript/v02.ru.md", edition="editions/v01/edition.ru.json"
    )
    project["manuscript_approval"] = {
        "manuscript": "manuscript/v02.md",
        "text_sha256": words_digest(MANUSCRIPT["v02"]),
        "approved_by": "owner",
        "approved_on": "2026-12-03",
    }
    project["cast_approval"] = {
        "board": "artbook/board-v02.json",
        "items": {
            key: hashlib.sha256(images[path]).hexdigest()
            for key, path in (
                ("mira", "artbook/characters/mira-v02.png"),
                ("pip", "artbook/characters/pip.png"),
                ("lineup", "artbook/lineup.png"),
            )
        },
        "approved_by": "owner",
        "approved_on": "2026-12-04",
        "neutral_faces_confirmed": True,
    }
    write(book / "project.json", project)
    return book


def make_draft(root: Path) -> Path:
    book = root / DRAFT
    write(
        book / "manuscript/v01.md",
        "# The Quiet Owl\n\n## S01 | Night | An owl on a branch\n\nThe owl said nothing at all.\n",
    )
    write(
        book / "project.json",
        {
            "schema_version": 1,
            "id": DRAFT,
            "title": "The Quiet Owl",
            "language": "en",
            "artifacts": {"manuscript": "manuscript/v01.md"},
        },
    )
    return book


def make_library(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    make_book(root)
    make_draft(root)
    return root


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: fixture_library.py <new library folder>")
    target = Path(sys.argv[1])
    if target.exists() and any(target.iterdir()):
        sys.exit(f"{target} is not empty")
    print(make_library(target))
