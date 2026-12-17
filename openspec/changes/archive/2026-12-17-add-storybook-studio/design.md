# Design

## Context

Studio is a FastAPI app with server-rendered HTML and small vanilla JS files. It reads a
library folder (one subfolder per book with `project.json`) and writes comments, text
versions and art-book reviews into the book folders. The Kit records renders as
compositions in `scenes/<ID>/attempts/vNN/` (prompt, checks, style) and receipts in
`renders/<job>/attempts/vNN.json` (one per generator call, `result.path` and `sha256`
on success); `artifacts.render_inventory` points each scene asset's `selected` at an
image and its attempt, and `build_edition.py` reads only that pointer.

## Goals / Non-Goals

**Goals:** any project launches Studio against its own library with one command from a
Kit checkout or the installed plugin; seeing and picking render variants without
editing JSON; reading a book in each of its languages.

**Non-Goals:** starting generations from Studio; authentication, remote access or
multi-user use; rebuilding editions from Studio; a Windows build (Studio uses `fcntl`
file locks; it runs on macOS and Linux like the rest of the author tooling).

## Decisions

- **Inside the plugin, `plugins/storybook-kit/studio/`.** The installed plugin then
  contains Studio and the `story-studio` skill can run it as
  `<skill-dir>/../../studio/studio.py`. Alternative: a top-level `studio/` — rejected,
  an installed plugin would not carry it.
- **PEP 723 script with a lock file.** `studio.py` declares exact pins for its direct
  dependencies (`fastapi`, `uvicorn`, `markdown-it-py`) and `exclude-newer`; `uv lock
  --script` writes `studio.py.lock` for the transitive ones. `uv run studio.py` installs
  into uv's cache, never into the plugin folder, and the launcher disables bytecode
  writes. Alternative: a `pyproject.toml` project — rejected, it creates a `.venv` in the
  plugin folder and needs `--project` on every call. The Kit scripts stay stdlib-only.
- **Tests outside the plugin.** `tests/studio/` has no `__init__.py`, so the stdlib job's
  `discover -s tests` skips it; a separate CI job exports the locked requirements with
  `uv export --script` and runs `discover -s tests/studio` with `httpx` for the test
  client. A distribution test checks the pins match the lock and the job exists.
- **Library path.** `--library` (default `./library`, relative to the caller's working
  directory) is passed to the app as `STORYBOOK_STUDIO_LIBRARY`. Host is fixed to
  127.0.0.1; there is no `--host` flag.
- **Variants are receipts.** A variant is one receipt; it shows the image only when the
  receipt succeeded and its stored file exists, and offers selection only when the file's
  SHA-256 equals the receipt's. Compositions without a receipt are listed separately.
  The scene's receipts are found at `renders/<scene-id lowercased>/attempts/`, the
  convention of `contact_sheet.py --candidates`.
- **Selection writes the Kit's pointer.** `selected` becomes
  `{"image": result.path, "attempt": <receipt path>}`, replacing any legacy inline
  `style_used` (which `style_status.py` forbids next to `attempt`). The receipt carries
  `style_used` and `fingerprint`, so `style_status.py` reports recorded provenance. The
  write is under the book's `studio/workspace.lock` and is optimistic: the client sends
  the image it saw selected and gets 409 if it changed. A book without an inventory gets
  `artbook/render-inventory.json` and `artifacts.render_inventory`, the documented path.
  A current selection is matched to a receipt by `attempt`; a legacy pointer (a
  `style.json`) is matched by image path.
- **Variant comments reuse `studio/comments.json`.** `artifact` is the receipt path and
  `scene` the scene ID, so agents that already read scene comments see them; no new file.
- **Translations.** Languages are the primary (`language`, `artifacts`) and each valid
  `translations` entry. The manuscript view takes `?lang=`; the reading view uses
  `artifacts.preview`, else the `html` named by `artifacts.edition`, and for a
  translation the `html` of its `edition.<lang>.json`. The switch lists only languages
  that have content for that view. Paragraph edits take `?lang=` and update the
  translation's `manuscript`; versioning keeps the language suffix
  (`v01.ru.md` → `v02.ru.md`).
- **Optional artifacts.** `edition` and `render_inventory` are read when valid and
  ignored when broken, so a book that opened before still opens.

## Risks / Trade-offs

- Third-party dependencies in a stdlib-only kit → confined to Studio, pinned and locked,
  scanned by the same CI; the scripts and their tests do not import them.
- Writing into books from a browser → loopback only, no auth by design; every path goes
  through the same inside-the-book check as before, and each write is atomic.
