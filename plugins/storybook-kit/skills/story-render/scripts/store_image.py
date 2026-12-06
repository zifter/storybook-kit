#!/usr/bin/env python3
"""Store one generated image by its SHA-256, reusing identical stored bytes."""

import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from plan_renders import digest
from style_status import has_image_container, project_path

SUFFIXES = {".jpg": ".jpg", ".jpeg": ".jpg", ".png": ".png", ".webp": ".webp"}


def store(root, source):
    content_type = SUFFIXES.get(source.suffix.lower())
    if not content_type:
        raise ValueError(f"Unsupported or incomplete image: {source}")
    root = root.resolve()
    folder = project_path(root, "assets/images")
    if not root.is_dir():
        raise ValueError("Book folder does not exist")
    folder.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=folder, suffix=content_type, delete=False) as copy:
        temporary = Path(copy.name)
    try:
        # Hash the exact bytes that will be made visible to the project.
        with source.open("rb") as input_file, temporary.open("wb") as target:
            for chunk in iter(lambda: input_file.read(1024 * 1024), b""):
                target.write(chunk)
        if not has_image_container(temporary):
            raise ValueError(f"Incomplete image: {source}")
        checksum = digest(temporary)
        name = f"assets/images/{checksum}{content_type}"
        result = project_path(root, name)
        try:
            os.link(temporary, result)
        except FileExistsError:
            if digest(result) != checksum:
                raise ValueError(
                    f"Image already exists with different bytes: {name}"
                ) from None
        return {"path": name, "sha256": checksum}
    finally:
        temporary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        result = store(args.project, args.image)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not store image: {error}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
