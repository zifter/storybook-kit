#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "fastapi==0.165.0",
#     "markdown-it-py==4.3.0",
#     "uvicorn==0.55.0",
# ]
#
# [tool.uv]
# exclude-newer = "2026-12-01T00:00:00Z"
# ///
"""Storybook Studio: view and review the books of a Storybook Kit library.

  uv run <kit>/plugins/storybook-kit/studio/studio.py                    # ./library
  uv run <kit>/plugins/storybook-kit/studio/studio.py --library <dir>    # another library

Studio reads and writes the book folders in place and listens on 127.0.0.1 only;
it has no authentication, so never expose the port.
"""

import argparse
import os
import sys
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--library",
        type=Path,
        default=Path("library"),
        help="folder with one subfolder per book (default: ./library)",
    )
    parser.add_argument("--port", type=int, default=8780, help="default: 8780")
    parser.add_argument("--open", action="store_true", help="open Studio in the browser")
    args = parser.parse_args(argv)
    library = args.library.expanduser().resolve()
    if not library.is_dir():
        parser.exit(1, f"No library folder at {library}\n")
    os.environ["STORYBOOK_STUDIO_LIBRARY"] = str(library)
    sys.dont_write_bytecode = True  # keep an installed plugin folder clean
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    import uvicorn

    url = f"http://{HOST}:{args.port}/"
    print(f"Storybook Studio: {url} (library {library})", flush=True)
    if args.open:
        webbrowser.open(url)
    uvicorn.run("storybook_studio.app:app", host=HOST, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
