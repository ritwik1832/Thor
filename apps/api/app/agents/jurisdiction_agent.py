"""Agent 3: Jurisdiction & Department Agent — deterministic PostGIS lookup only."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.agents.schemas import (
    AreaType,
    ExtractedIssue,
    JurisdictionCandidate,
    JurisdictionOutput,
)

# Provisional service-to-department mapping aligned with Migration 000500
PROVISIONAL_DEPT_BY_CATEGORY: dict[str, tuple[int, str]] = {
    "garbage": (10, "Municipal Administration & Urban Development"),
    "drainage": (10, "Municipal Administration & Urban Development"),
    "sewage": (10, "Municipal Administration & Urban Development"),
    "streetlight": (10, "Municipal Administration & Urban Development"),
    "sanitation": (10, "Municipal Administration & Urban Development"),
    "road_damage": (12, "Panchayat Raj & Rural Development"),
    "drinking_water": (12, "Panchayat Raj & Rural Development"),
    "stagnant_water": (25, "Health, Medical & Family Welfare"),
    "public_health": (25, "Health, Medical & Family Welfare"),
    "general_civic": (12, "Panchayat Raj & Rural Development"),
}


def run_jurisdiction_lookup(
    *,
    issues: list[ExtractedIssue],
    latitude: float | None,
    longitude: float | None,
    area_hint: AreaType = "unknown",
    postgis_lookup: Callable[[float, float], list[dict[str, Any]]] | None = None,
) -> JurisdictionOutput:
    """Resolve responsible jurisdiction & departments WITHOUT LLM boundary guessing."""
    candidates: list[JurisdictionCandidate] = []
    seen_cats: set[str] = set()
    for issue in issues:
        if issue.category in seen_cats:
            continue
        seen_cats.add(issue.category)
        dept_code, dept_name = PROVISIONAL_DEPT_BY_CATEGORY.get(
            issue.category, (12, "Panchayat Raj & Rural Development")
        )
        # In rural areas, municipal categories map provisionally to PR&RD (Dept 12)
        if area_hint == "rural" and dept_code == 10:
            dept_code, dept_name = 12, "Panchayat Raj & Rural Development"
        candidates.append(
            JurisdictionCandidate(
                department_code=dept_code,
                department_name=dept_name,
                category=issue.category,
                mapping_status="provisional",
            )
        )

    if latitude is None or longitude is None:
        return JurisdictionOutput(
            area_classification=area_hint,
            location_ambiguous=True,
            needs_citizen_confirmation=True,
            confirmation_prompt_en=(
                "Location coordinates are missing. Please confirm your ward or "
                "village before routing."
            ),
            confirmation_prompt_te=("లొకేషన్ కోఆర్డినేట్లు లేవు. దయచేసి మీ వార్డు లేదా గ్రామాన్ని నిర్ధారించండి."),
            responsible_departments=candidates,
            lookup_method="missing_coordinates",
        )

    matches = postgis_lookup(latitude, longitude) if postgis_lookup else []
    if not matches:
        return JurisdictionOutput(
            area_classification=area_hint,
            location_ambiguous=True,
            needs_citizen_confirmation=True,
            confirmation_prompt_en=(
                "No verified jurisdiction polygon matched these coordinates. "
                "Please confirm the area."
            ),
            confirmation_prompt_te=("ఈ కోఆర్డినేట్లకు సరిపోయే అధికారిక సరిహద్దు లభించలేదు. దయచేసి ప్రాంతాన్ని నిర్ధారించండి."),
            responsible_departments=candidates,
            lookup_method="no_matching_boundary",
        )

    top = matches[0]
    area = top.get("classification", area_hint)
    if area not in ("urban", "rural", "unknown"):
        area = area_hint

    # Re-scope Dept 10 -> Dept 12 if PostGIS confirms rural jurisdiction
    if area == "rural":
        candidates = [
            JurisdictionCandidate(
                department_code=12 if c.department_code == 10 else c.department_code,
                department_name=(
                    "Panchayat Raj & Rural Development"
                    if c.department_code == 10
                    else c.department_name
                ),
                category=c.category,
                mapping_status=c.mapping_status,
            )
            for c in candidates
        ]

    return JurisdictionOutput(
        area_classification=area,
        jurisdiction_code=top.get("code"),
        jurisdiction_name=top.get("name_en"),
        is_synthetic_boundary=bool(top.get("is_synthetic", False)),
        location_ambiguous=len(matches) > 1,
        needs_citizen_confirmation=bool(top.get("is_synthetic", False)) or len(matches) > 1,
        responsible_departments=candidates,
        lookup_method="postgis",
    )
