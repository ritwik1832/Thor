"""Image orientation normalization, EXIF/GPS stripping, and safe re-encoding."""

from __future__ import annotations

import hashlib
import io

from PIL import Image, ImageOps

from app.vision.config import VisionConfig
from app.vision.image_validation import generate_safe_storage_key, validate_image_bytes
from app.vision.schemas import ValidatedImageInfo

_EXIF_ORIENTATION_TAG = 274
_EXIF_GPS_INFO_TAG = 34853


def sanitize_and_preprocess_image(
    data: bytes,
    *,
    owner_id: str,
    complaint_id: str | None = None,
    config: VisionConfig | None = None,
) -> tuple[bytes, ValidatedImageInfo]:
    """Validate, normalize orientation, strip ALL EXIF/GPS metadata, and resize safely.

    Returns `(sanitized_bytes, metadata)` ready for storage and multimodal inference.
    """
    cfg = config or VisionConfig()
    pil_format, mime_type, ext, orig_w, orig_h = validate_image_bytes(data, config=cfg)

    with Image.open(io.BytesIO(data)) as raw_img:
        raw_exif = raw_img.getexif()
        had_orientation = bool(raw_exif and raw_exif.get(_EXIF_ORIENTATION_TAG) not in (None, 1))
        had_gps = bool(raw_exif and _EXIF_GPS_INFO_TAG in raw_exif)

        # Normalize rotation according to EXIF orientation before dropping metadata
        oriented = ImageOps.exif_transpose(raw_img)

        # Resize down for bandwidth-friendly analysis while preserving aspect ratio
        if max(oriented.size) > cfg.max_analysis_side_px:
            oriented.thumbnail(
                (cfg.max_analysis_side_px, cfg.max_analysis_side_px),
                Image.Resampling.LANCZOS,
            )

        # Rebuild clean pixel-only image so zero EXIF/ICC/XMP/GPS metadata survives
        target_mode = "RGBA" if pil_format in ("PNG", "WEBP") and "A" in oriented.mode else "RGB"
        converted = oriented.convert(target_mode)
        clean = Image.new(target_mode, converted.size)
        clean.paste(converted)

        out_buf = io.BytesIO()
        if pil_format == "JPEG":
            clean.save(out_buf, format="JPEG", quality=cfg.jpeg_quality, optimize=True)
        elif pil_format == "PNG":
            clean.save(out_buf, format="PNG", optimize=True)
        else:
            clean.save(out_buf, format="WEBP", quality=cfg.jpeg_quality, method=4)

        sanitized_bytes = out_buf.getvalue()
        san_w, san_h = clean.size

    image_id, safe_filename, storage_key = generate_safe_storage_key(
        owner_id=owner_id,
        extension=ext,
        complaint_id=complaint_id,
    )
    sha256_hex = hashlib.sha256(sanitized_bytes).hexdigest()

    meta = ValidatedImageInfo(
        image_id=image_id,
        safe_filename=safe_filename,
        storage_object_key=storage_key,
        mime_type=mime_type,  # type: ignore[arg-type]
        format_name=pil_format,  # type: ignore[arg-type]
        original_width_px=orig_w,
        original_height_px=orig_h,
        original_size_bytes=len(data),
        sanitized_width_px=san_w,
        sanitized_height_px=san_h,
        sanitized_size_bytes=len(sanitized_bytes),
        sanitized_sha256=sha256_hex,
        exif_stripped=True,
        orientation_normalized=had_orientation,
        embedded_gps_removed=had_gps,
    )
    return sanitized_bytes, meta
