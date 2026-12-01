"""Image validation, optimisation and responsive variant helpers."""

import io
import re
import uuid
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone
from django.utils.text import slugify
from PIL import Image, ImageOps, UnidentifiedImageError

from core.storage import private_storage

MAX_PHOTO_BYTES = 8 * 1024 * 1024
MIN_PHOTO_WIDTH = 300
MIN_PHOTO_HEIGHT = 300
MAX_PIXELS = 60_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
VARIANT_WIDTHS = (480, 800, 1200, 1600)

Image.MAX_IMAGE_PIXELS = MAX_PIXELS

# Uploads are validated with Pillow. This catches fake extensions and corrupted
# files before anything is written to disk.
def _load_image(source):
    if isinstance(source, (str, Path)):
        try:
            image = Image.open(source)
            image.load()
            return image
        except (UnidentifiedImageError, OSError):
            raise ValidationError("Dit bestand is geen geldige afbeelding.")

    try:
        source.seek(0)
        image = Image.open(source)
        image_format = image.format
        image.load()
        source.seek(0)
    except (UnidentifiedImageError, OSError, ValueError):
        raise ValidationError("Dit bestand is geen geldige afbeelding.")

    if image_format not in ALLOWED_FORMATS:
        raise ValidationError("Gebruik een JPG-, PNG- of WebP-afbeelding.")
    return image


def validate_image_upload(upload, max_bytes=MAX_PHOTO_BYTES):
    if not upload:
        return
    if upload.size > max_bytes:
        raise ValidationError(
            f"De afbeelding is te groot ({round(upload.size / 1024 / 1024, 1)} MB). "
            f"Maximaal {round(max_bytes / 1024 / 1024)} MB per foto."
        )
    image = _load_image(upload)
    if image.width < MIN_PHOTO_WIDTH or image.height < MIN_PHOTO_HEIGHT:
        raise ValidationError(
            f"De afbeelding is te klein. Gebruik minimaal "
            f"{MIN_PHOTO_WIDTH} × {MIN_PHOTO_HEIGHT} pixels."
        )
    if image.width * image.height > MAX_PIXELS:
        raise ValidationError("De afbeelding heeft een te hoge resolutie.")


def _normalise(image):
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    ):
        background = Image.new("RGB", image.size, (255, 255, 255))
        alpha = image.convert("RGBA").split()[-1]
        background.paste(image.convert("RGBA"), mask=alpha)
        return background
    return image.convert("RGB")


def _save_variant(image, name, quality=82):
    buffer = io.BytesIO()
    image.save(buffer, format="WEBP", quality=quality, method=6, optimize=True)
    return default_storage.save(name, ContentFile(buffer.getvalue()))


def save_public_image(source, folder, base_name, max_width=1600):
    """Re-encode an upload to WebP and store responsive variants.

    Returns the storage name of the largest variant. The original EXIF data
    (including GPS coordinates) is discarded.
    """
    image = _normalise(_load_image(source))
    if image.width > max_width:
        ratio = max_width / image.width
        image = image.resize(
            (max_width, max(1, round(image.height * ratio))), Image.LANCZOS
        )

    stem = slugify(base_name or "afbeelding")[:48] or "afbeelding"
    unique = f"{stem}-{uuid.uuid4().hex[:8]}"
    target_widths = [width for width in VARIANT_WIDTHS if width <= image.width]
    if not target_widths:
        target_widths = [image.width]

    saved = []
    for width in target_widths:
        variant = image
        if width != image.width:
            height = max(1, round(image.height * width / image.width))
            variant = image.resize((width, height), Image.LANCZOS)
        name = f"{folder}/{unique}-{width}.webp"
        saved.append(_save_variant(variant, name))
    return saved[-1]


def save_private_image(source, folder="leads", max_width=1800):
    """Store a customer photo in private storage, without EXIF data.

    Returns (full_name, thumbnail_name).
    """
    image = _normalise(_load_image(source))
    if image.width > max_width:
        ratio = max_width / image.width
        image = image.resize(
            (max_width, max(1, round(image.height * ratio))), Image.LANCZOS
        )

    now = timezone.localtime()
    unique = uuid.uuid4().hex
    prefix = f"{folder}/{now:%Y/%m}/{unique}"
    storage = private_storage()

    full_name = f"{prefix}.webp"
    buffer = io.BytesIO()
    image.save(buffer, format="WEBP", quality=84, method=6, optimize=True)
    storage.save(full_name, ContentFile(buffer.getvalue()))

    thumb = image.copy()
    thumb.thumbnail((640, 640), Image.LANCZOS)
    buffer = io.BytesIO()
    thumb.save(buffer, format="WEBP", quality=78, method=6, optimize=True)
    thumb_name = f"{prefix}-thumb.webp"
    storage.save(thumb_name, ContentFile(buffer.getvalue()))

    return full_name, thumb_name


def _variant_stem(name):
    path = Path(name)
    match = re.match(r"(.+)-\d+$", path.stem)
    stem = match.group(1) if match else path.stem
    return path.parent, stem


def delete_public_image(name):
    """Delete a public image and all of its responsive variants."""
    if not name or str(name).startswith(("http://", "https://")):
        return
    try:
        parent, stem = _variant_stem(name)
        root = Path(settings.MEDIA_ROOT) / parent
        if root.is_dir():
            for candidate in root.glob(f"{stem}-*.webp"):
                candidate.unlink(missing_ok=True)
        if default_storage.exists(name):
            default_storage.delete(name)
        variant_urls.cache_clear()
        image_dimensions.cache_clear()
    except OSError:
        pass


def delete_private_image(name):
    if not name:
        return
    storage = private_storage()
    try:
        if storage.exists(name):
            storage.delete(name)
    except OSError:
        pass


@lru_cache(maxsize=512)
def variant_urls(name):
    """Return ((url, width), ...) for the variants that exist on disk."""
    if not name:
        return ()
    path = Path(name)
    match = re.match(r"(.+)-\d+$", path.stem)
    stem = match.group(1) if match else path.stem
    variants = []
    for width in VARIANT_WIDTHS:
        candidate = f"{path.parent.as_posix()}/{stem}-{width}.webp"
        if default_storage.exists(candidate):
            variants.append((default_storage.url(candidate), width))
    if not variants:
        # Fall back to the stored image itself (e.g. legacy uploads).
        if default_storage.exists(name):
            variants.append((default_storage.url(name), 0))
    return tuple(variants)


@lru_cache(maxsize=512)
def image_dimensions(name):
    """Return the intrinsic (width, height) of a stored public image."""
    if not name:
        return (0, 0)
    try:
        with default_storage.open(name, "rb") as handle:
            image = Image.open(handle)
            return image.size
    except (OSError, ValueError):
        return (0, 0)
