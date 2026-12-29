"""Strict image content validation (magic bytes + Pillow decode + dimension guards).

Never trusts filename extensions or client-declared MIME headers alone.
Generates safe UUID-based filenames & Storage object keys (ignores user filenames).
"""

from __future__ import annotations

import io
import uuid
import warnings

from PIL import Image, UnidentifiedImageError

from app.vision.config import ALLOWED_PIL_FORMATS, VisionConfig
from app.vision.schemas import ImageValidationError


def _matches_magic_bytes(data: bytes) -> str | None:
    """Verify binary file signature matches JPEG, PNG, or WebP."""
    if len(data) < 12:
        return None
    if data[:3] == b"\xff\xd8\xff":
        return "JPEG"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "PNG"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WEBP"
    return None


def generate_safe_storage_key(
    *,
    owner_id: str,
    extension: str,
    complaint_id: str | None = None,
) -> tuple[str, str, str]:
    """Generate `(image_id, safe_filename, storage_object_key)` using UUID4 only."""
    image_id = str(uuid.uuid4())
    safe_owner = "".join(ch for ch in owner_id if ch.isalnum() or ch == "-")[:64] or "user"
    safe_comp = (
        "".join(ch for ch in complaint_id if ch.isalnum() or ch == "-")[:64]
        if complaint_id
        else "unlinked"
    )
    safe_ext = extension.lower().lstrip(".")
    if safe_ext not in ("jpg", "png", "webp"):
        raise ImageValidationError("unsupported_format", "Unsupported image extension.")
    safe_filename = f"{image_id}.{safe_ext}"
    object_key = f"{safe_owner}/{safe_comp}/{safe_filename}"
    return image_id, safe_filename, object_key


def validate_image_bytes(
    data: bytes,
    *,
    config: VisionConfig | None = None,
) -> tuple[str, str, str, int, int]:
    """Validate raw image bytes and return `(pil_format, mime_type, ext, width, height)`."""
    cfg = config or VisionConfig()
    if not data:
        raise ImageValidationError("empty_file", "Uploaded image file is empty.")
    if len(data) > cfg.max_file_bytes:
        raise ImageValidationError(
            "file_too_large",
            f"Image exceeds maximum allowed size of {cfg.max_file_bytes} bytes.",
        )

    sig_format = _matches_magic_bytes(data)
    if sig_format is None:
        raise ImageValidationError(
            "unsupported_format",
            "Only valid JPEG, PNG, and WebP photographs are accepted. "
            "Documents (PDF/DOCX) and spoofed files are rejected.",
        )

    Image.MAX_IMAGE_PIXELS = cfg.max_image_pixels
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as img:
                img.verify()
            with Image.open(io.BytesIO(data)) as img2:
                pil_format = (img2.format or "").upper()
                width, height = img2.size
    except Image.DecompressionBombError as exc:
        raise ImageValidationError(
            "image_bomb_rejected",
            "Image pixel count exceeds safe processing limit.",
        ) from exc
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombWarning) as exc:
        raise ImageValidationError(
            "corrupted_image",
            "Uploaded file is corrupted or not a valid image.",
        ) from exc

    if pil_format not in ALLOWED_PIL_FORMATS or pil_format != sig_format:
        raise ImageValidationError(
            "format_mismatch",
            "Image binary signature does not match decoded image format.",
        )

    if (
        width < cfg.min_dimension_px
        or height < cfg.min_dimension_px
        or width > cfg.max_dimension_px
        or height > cfg.max_dimension_px
    ):
        raise ImageValidationError(
            "invalid_dimensions",
            f"Image dimensions ({width}x{height}) must be between "
            f"{cfg.min_dimension_px}px and {cfg.max_dimension_px}px.",
        )

    mime_type, ext = ALLOWED_PIL_FORMATS[pil_format]
    return pil_format, mime_type, ext, width, height
