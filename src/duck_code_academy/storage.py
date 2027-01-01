"""Private image storage with generated names and strict content validation."""

from __future__ import annotations

import secrets
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from duck_code_academy.config import get_settings

ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


def save_teacher_image(uploaded_file, upload_dir: Path | None = None) -> str:
    destination = (upload_dir or get_settings().upload_dir).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    data = uploaded_file.getvalue()
    if len(data) > get_settings().max_upload_bytes:
        raise ValueError("Image must be 5 MB or smaller.")
    try:
        image = Image.open(BytesIO(data))
        image_format = image.format
        dimensions = image.width * image.height
        frame_count = getattr(image, "n_frames", 1)
        image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Upload a valid JPG, PNG, or WebP image.") from exc
    if image_format not in ALLOWED_FORMATS:
        raise ValueError("Upload a valid JPG, PNG, or WebP image.")
    if dimensions > 20_000_000:
        raise ValueError("Image dimensions must be 20 megapixels or smaller.")
    if frame_count != 1:
        raise ValueError("Animated profile images are not supported.")
    filename = f"{secrets.token_urlsafe(20)}{ALLOWED_FORMATS[image_format]}"
    target = (destination / filename).resolve()
    if not target.is_relative_to(destination):
        raise ValueError("Invalid upload path.")
    image = Image.open(BytesIO(data))
    image.thumbnail((2000, 2000), Image.Resampling.LANCZOS)
    cleaned = BytesIO()
    if image_format == "JPEG":
        image.convert("RGB").save(cleaned, format="JPEG", quality=88, optimize=True)
    elif image_format == "PNG":
        image.save(cleaned, format="PNG", optimize=True)
    else:
        image.save(cleaned, format="WEBP", quality=88, method=4)
    target.write_bytes(cleaned.getvalue())
    return str(target)


def is_stored_image(path: str) -> bool:
    if not path:
        return False
    root = get_settings().upload_dir.resolve()
    candidate = Path(path).resolve()
    return candidate.is_relative_to(root) and candidate.is_file()
