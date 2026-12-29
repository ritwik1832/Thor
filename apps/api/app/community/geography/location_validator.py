"""Location validation with strict precision classification.

SAFETY INVARIANTS:
- Never silently upgrade spoken/approximate text to GPS coordinates.
- Never allow unverified points to drive official jurisdiction boundary decisions.
- Require explicit citizen GPS permission before reading device coordinates.
"""

from __future__ import annotations

import math

from app.community.schemas import LocationPrecision, ValidatedLocation


def validate_location(
    *,
    latitude: float | None,
    longitude: float | None,
    location_precision: LocationPrecision = "LOCATION_UNVERIFIED",
    gps_permission_granted: bool = False,
    locality_name: str | None = None,
) -> ValidatedLocation:
    """Validate geographic coordinates and compute permitted downstream uses."""
    if latitude is None and longitude is None:
        return ValidatedLocation(
            is_valid=False,
            location_precision="LOCATION_UNVERIFIED",
            usable_for_clustering=False,
            usable_for_exact_jurisdiction=False,
            reason=(
                f"GPS unavailable; locality description '{locality_name}' retained as unverified."
                if locality_name
                else "No coordinates or locality provided."
            ),
            voice_follow_up_en=(
                "Location permission is not enabled. Please tell me your village or locality name."
            ),
            voice_follow_up_te=("లొకేషన్ అనుమతి లేదు. దయచేసి మీ గ్రామం లేదా ప్రాంతం పేరును చెప్పండి."),
        )

    if latitude is None or longitude is None:
        return ValidatedLocation(
            is_valid=False,
            location_precision="LOCATION_UNVERIFIED",
            usable_for_clustering=False,
            usable_for_exact_jurisdiction=False,
            reason="Incomplete coordinate pair: both latitude and longitude are required.",
            voice_follow_up_en=(
                "Your location is incomplete. Please share your village or ward name."
            ),
            voice_follow_up_te="మీ లొకేషన్ వివరాలు అసంపూర్ణంగా ఉన్నాయి. దయచేసి మీ గ్రామం లేదా వార్డు పేరును చెప్పండి.",
        )

    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not (-90.0 <= latitude <= 90.0)
        or not (-180.0 <= longitude <= 180.0)
    ):
        return ValidatedLocation(
            is_valid=False,
            location_precision="LOCATION_UNVERIFIED",
            usable_for_clustering=False,
            usable_for_exact_jurisdiction=False,
            reason=f"Invalid coordinates ({latitude}, {longitude}) outside WGS84 bounds.",
            voice_follow_up_en="That location could not be verified. Please tell me your locality.",
            voice_follow_up_te="ఆ లొకేషన్ ధృవీకరించలేకపోయాము. దయచేసి మీ ప్రాంతం పేరును చెప్పండి.",
        )

    # Guard against common default (0, 0) "Null Island" bug
    if abs(latitude) < 1e-6 and abs(longitude) < 1e-6:
        return ValidatedLocation(
            is_valid=False,
            location_precision="LOCATION_UNVERIFIED",
            usable_for_clustering=False,
            usable_for_exact_jurisdiction=False,
            reason="Coordinates (0, 0) rejected as Null Island placeholder.",
            voice_follow_up_en="No valid GPS signal received. Please tell me your village or ward.",
            voice_follow_up_te="సరైన GPS సిగ్నల్ రాలేదు. దయచేసి మీ గ్రామం లేదా వార్డు పేరును చెప్పండి.",
        )

    # Never mark coordinates GPS_VERIFIED without explicit GPS consent
    effective_precision: LocationPrecision = location_precision
    if effective_precision == "GPS_VERIFIED" and not gps_permission_granted:
        effective_precision = "LOCALITY_APPROXIMATE"

    usable_clustering = effective_precision in (
        "GPS_VERIFIED",
        "ADDRESS_CONFIRMED",
        "LOCALITY_APPROXIMATE",
    )
    usable_exact_jurisdiction = effective_precision in ("GPS_VERIFIED", "ADDRESS_CONFIRMED")

    return ValidatedLocation(
        is_valid=True,
        latitude=round(latitude, 6),
        longitude=round(longitude, 6),
        location_precision=effective_precision,
        usable_for_clustering=usable_clustering,
        usable_for_exact_jurisdiction=usable_exact_jurisdiction,
        reason=(
            f"Valid WGS84 point ({effective_precision})."
            if usable_exact_jurisdiction
            else (
                f"Valid WGS84 point ({effective_precision}) — excluded from exact "
                "boundary decisions."
            )
        ),
    )
