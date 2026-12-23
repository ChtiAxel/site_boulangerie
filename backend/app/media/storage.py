"""Product photo storage: resized WebP variants on disk under MEDIA_DIR/products."""

import io
import uuid
from pathlib import Path

from PIL import Image, ImageOps

from app.config import get_settings

WIDTHS = (480, 960, 1600)
QUALITY = 82
# MPO is what Pillow reports for phone "multi-picture" JPEGs: first frame is a normal JPEG.
ALLOWED_FORMATS = {"JPEG", "MPO", "PNG", "WEBP"}
MAX_PIXELS = 40_000_000  # decompression-bomb guard


class InvalidImageError(Exception):
    """The payload is not a usable JPEG, PNG or WebP image."""


def products_dir() -> Path:
    return Path(get_settings().media_dir) / "products"


def _decode(data: bytes) -> Image.Image:
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in ALLOWED_FORMATS:
                raise InvalidImageError
            if probe.width * probe.height > MAX_PIXELS:
                raise InvalidImageError
            img = ImageOps.exif_transpose(probe)
            img.load()
    except InvalidImageError:
        raise
    except Exception as exc:  # Pillow raises many types on bad input
        raise InvalidImageError from exc
    has_alpha = img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info
    return img.convert("RGBA" if has_alpha else "RGB")


def save_photo(data: bytes) -> str:
    """Write the three WebP variants and return the new key.

    A source narrower than a target width is never upscaled: that file keeps the
    source width. Files already written are removed if a later write fails.
    """
    img = _decode(data)
    key = uuid.uuid4().hex
    out = products_dir()
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    try:
        for w in WIDTHS:
            width = min(w, img.width)
            height = max(1, round(img.height * width / img.width))
            variant = img if width == img.width else img.resize((width, height), Image.LANCZOS)
            path = out / f"{key}-{w}.webp"
            written.append(path)
            variant.save(path, format="WEBP", quality=QUALITY)
    except Exception as exc:
        for p in written:
            p.unlink(missing_ok=True)
        if isinstance(exc, OSError):
            raise
        raise InvalidImageError from exc
    return key


def delete_photo(key: str) -> None:
    for w in WIDTHS:
        (products_dir() / f"{Path(key).name}-{w}.webp").unlink(missing_ok=True)
