"""Configurable limits and supported formats for multimodal vision processing."""

from __future__ import annotations

from dataclasses import dataclass

ALLOWED_MIME_TYPES: frozenset[str] = frozenset({"image/jpeg", "image/png", "image/webp"})
ALLOWED_PIL_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}

SUPPORTED_VISION_CATEGORIES: tuple[str, ...] = (
    "garbage",
    "drainage",
    "sewage",
    "drinking_water",
    "road_damage",
    "streetlight",
)


@dataclass(frozen=True)
class VisionConfig:
    """Explicit image security, preprocessing, and model configuration."""

    max_file_bytes: int = 8_388_608  # 8 MiB
    min_dimension_px: int = 64
    max_dimension_px: int = 4096
    max_analysis_side_px: int = 1280
    max_image_pixels: int = 16_777_216  # 16 MP decompression-bomb guard
    jpeg_quality: int = 85
    low_confidence_threshold: float = 0.60
    strip_exif_always: bool = True
    require_explicit_gps_exif_consent: bool = True
