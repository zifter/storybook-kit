#!/usr/bin/env python3
"""Store one generated image by its SHA-256, reusing identical stored bytes.

The format (PNG, JPEG or WebP) is read from the file's bytes, not its name, and the
stored file gets the matching suffix: a JPEG written to `output.png` is stored as
`assets/images/<sha256>.jpg`."""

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
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from plan_renders import digest
from style_status import FORMAT_SUFFIXES, has_image_container, image_format, project_path

def store(root, source):
    kind = image_format(source) if source.is_file() else None
    if kind is None:
        raise ValueError(f"Not a PNG, JPEG or WebP image: {source}")
    content_type = FORMAT_SUFFIXES[kind]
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
            raise ValueError(f"Incomplete {kind} image (truncated or damaged): {source}")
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
        return {"path": name, "sha256": checksum, "format": kind}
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
