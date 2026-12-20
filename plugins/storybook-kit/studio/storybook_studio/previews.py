"""Sized previews of book images, so a page of thumbnails does not load every original.

`/storybook/<book>/preview/<width>/<path>` serves a JPEG no wider than `width` (one of
WIDTHS) made with Pillow from a PNG, JPEG or WebP inside the book. Previews are cached
outside the book (STORYBOOK_STUDIO_CACHE, else the user's cache folder), keyed by the
file's path, size and modification time, so Studio never writes into a book for them.
Without Pillow, or for an image already that small, the original is served. Every
preview links to its original.
"""

import hashlib
import os
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from .library import IMAGES, library_root, project_file, read_project

router = APIRouter(prefix="/storybook/{slug}/preview")
WIDTHS = (320, 640, 1280)
CACHE_ENV = "STORYBOOK_STUDIO_CACHE"
QUALITY = 82

try:  # Pillow is pinned in studio.py; a missing one only disables resizing.
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover - exercised by the no-Pillow fallback test
    Image = ImageOps = None


def cache_folder() -> Path:
    configured = os.environ.get(CACHE_ENV)
    if configured:
        return Path(configured)
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "storybook-studio" / "previews"


def version(path: Path) -> str:
    stat = path.stat()
    return f"{stat.st_size:x}-{stat.st_mtime_ns:x}"


def preview_url(slug: str, relative: str, width: int) -> str:
    """The preview URL of a book image, with its version so a changed file is refetched."""
    try:
        path = project_file((library_root() / slug).resolve(), relative)
        stamp = version(path)
    except (OSError, ValueError):
        stamp = "0"
    return f"/storybook/{slug}/preview/{width}/{quote(relative)}?v={stamp}"


def preview_img(
    slug: str,
    relative: str,
    alt: str,
    width: int = 640,
    sizes: str | None = None,
    extra: str = "",
) -> str:
    """An <img> of a preview with a srcset of the widths up to `width` (alt is escaped)."""
    widths = [w for w in WIDTHS if w <= width] or [WIDTHS[0]]
    srcset = ", ".join(f"{preview_url(slug, relative, w)} {w}w" for w in widths)
    size_hint = sizes or f"(max-width: {width}px) 100vw, {width}px"
    return (
        f'<img src="{preview_url(slug, relative, widths[-1])}" '
        f'srcset="{escape(srcset, quote=True)}" sizes="{escape(size_hint, quote=True)}" '
        f'alt="{escape(alt, quote=True)}" loading="lazy" decoding="async"{extra}>'
    )


def make_preview(source: Path, width: int) -> Path | None:
    """The cached preview file, made if needed; None when the original should be served."""
    if Image is None:
        return None
    key = hashlib.sha256(f"{source}\0{version(source)}\0{width}".encode()).hexdigest()
    target = cache_folder() / key[:2] / f"{key}.jpg"
    if target.is_file():
        return target
    try:
        with Image.open(source) as image:
            if image.width <= width:
                return None
            image = ImageOps.exif_transpose(image)
            image.thumbnail((width, width * 4))
            if image.mode not in ("RGB", "L"):
                image = image.convert("RGBA")
                flat = Image.new("RGB", image.size, (255, 255, 255))
                flat.paste(image, mask=image.getchannel("A"))
                image = flat
            target.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=target.parent, suffix=".jpg", delete=False) as file:
                temporary = Path(file.name)
            try:
                image.save(temporary, "JPEG", quality=QUALITY, progressive=True, optimize=True)
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    return target


@router.get("/{width}/{relative:path}")
def preview(slug: str, width: int, relative: str):
    if width not in WIDTHS:
        raise HTTPException(404, "Unsupported preview width")
    root = library_root()
    read_project(root, slug)
    folder = (root / slug).resolve()
    path = project_file(folder, relative)
    media_type = IMAGES.get(path.suffix.lower())
    if media_type is None:
        raise HTTPException(404, "Not an image")
    made = make_preview(path, width)
    headers = {"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"}
    if made is None:
        return FileResponse(path, media_type=media_type, headers=headers)
    return FileResponse(made, media_type="image/jpeg", headers=headers)
