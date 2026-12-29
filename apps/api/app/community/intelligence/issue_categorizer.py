"""Category normalization helper for community analytics and clustering."""

from __future__ import annotations

from app.community.config import CommunityConfig

CANONICAL_CATEGORIES: tuple[str, ...] = (
    "drainage",
    "garbage",
    "sewage",
    "drinking_water",
    "road_damage",
    "streetlight",
    "stagnant_water",
    "sanitation",
    "public_health",
    "general_civic",
)

HEALTH_SIGNAL_CATEGORIES: frozenset[str] = frozenset(
    {"stagnant_water", "sewage", "drainage", "sanitation", "public_health"}
)


def normalize_category(raw: str, config: CommunityConfig | None = None) -> str:
    """Normalize incoming civic category strings into canonical slugs."""
    cfg = config or CommunityConfig()
    key = raw.strip().lower().replace(" ", "_").replace("-", "_")
    if key in CANONICAL_CATEGORIES:
        return key
    return cfg.category_aliases.get(key, key or "general_civic")
