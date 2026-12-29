"""Reproducible synthetic Andhra Pradesh demonstration dataset (is_simulated=True).

IMPORTANT:
- Every locality name is explicitly FICTIONAL for demonstration purposes.
- Every record has `is_simulated=True`.
- Never mixed with genuine citizen submissions.
- Demonstrates:
  1. Drainage hotspot (7 reports, fictional Demo Sector Alpha)
  2. Garbage accumulation hotspot (6 reports, fictional Demo Colony Beta)
  3. Drinking-water cluster (5 reports, fictional Demo Village Gamma)
  4. Streetlight cluster (5 reports, fictional Demo Ward Delta)
  5. Duplicate & related sewage/drainage pair
  6. Recurring unresolved issues across prior & current 7-day windows
  7. Isolated sparse complaints (suppressed by privacy min=5 threshold!)
  8. Missing GPS complaints (unverified location handling)
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.community.schemas import ComplaintRecord


def build_synthetic_demo_complaints(anchor: datetime | None = None) -> list[ComplaintRecord]:
    """Return a deterministic synthetic dataset anchored to `anchor` (UTC)."""
    now = anchor or datetime.now(UTC)
    records: list[ComplaintRecord] = []

    def add(
        idx: int,
        ref_tag: str,
        desc: str,
        cats: list[str],
        lat: float | None,
        lng: float | None,
        precision: str,
        locality: str,
        dept_code: int,
        dept_name: str,
        days_ago: float,
        status: str = "submitted",
        priority: str = "medium",
        citizen_idx: int | None = None,
    ) -> None:
        cid = f"demo-cmp-{idx:03d}"
        records.append(
            ComplaintRecord(
                id=cid,
                reference_code=f"DEMO-AP-{ref_tag}-{idx:03d}",
                description=desc,
                categories=cats,
                latitude=lat,
                longitude=lng,
                location_precision=precision,  # type: ignore[arg-type]
                locality_name=locality,
                jurisdiction_id=None,
                jurisdiction_verified=False,
                department_code=dept_code,
                department_name=dept_name,
                status=status,
                priority=priority,
                created_at=now - timedelta(days=days_ago),
                is_simulated=True,
                citizen_id=f"demo-citizen-{citizen_idx or idx:03d}",
            )
        )

    dept_mu = (10, "Municipal Administration & Urban Development")
    dept_pr = (12, "Panchayat Raj & Rural Development")
    dept_hl = (25, "Health, Medical & Family Welfare")

    # 1. Drainage hotspot (7 reports within ~160m around fictional Demo Sector Alpha)
    base_d = (16.5062, 80.6480)
    drain_offsets = [
        (
            0.0000,
            0.0000,
            1.0,
            "Drainage blocked near fictional Demo School Alpha; water overflowing",
        ),
        (0.0004, 0.0003, 1.5, "Drainage blocked near Demo School Alpha gate with foul smell"),
        (-0.0003, 0.0004, 2.2, "Sewage overflow and blocked drainage behind Demo School Alpha"),
        (0.0006, -0.0002, 3.0, "Open storm drainage clogged after rain in Demo Sector Alpha"),
        (-0.0005, -0.0003, 5.1, "Drainage slab broken causing stagnant water in Demo Sector Alpha"),
        (0.0002, 0.0007, 8.5, "Recurring drainage blockage near Demo Market lane"),
        (
            -0.0002,
            0.0002,
            10.2,
            "Unresolved drainage overflow reported last week in Demo Sector Alpha",
        ),
    ]
    for i, (dlat, dlng, days, desc) in enumerate(drain_offsets, start=1):
        cats = (
            ["drainage", "sewage"]
            if "Sewage" in desc
            else (["drainage", "stagnant_water"] if "stagnant" in desc else ["drainage"])
        )
        add(
            i,
            "DRN",
            desc,
            cats,
            base_d[0] + dlat,
            base_d[1] + dlng,
            "GPS_VERIFIED",
            "Demo Sector Alpha (Fictional)",
            dept_mu[0],
            dept_mu[1],
            days,
            status="in_progress" if i == 6 else "submitted",
            priority="high" if i <= 3 else "medium",
        )

    # 2. Garbage accumulation hotspot (6 reports, fictional Demo Colony Beta)
    base_g = (16.5190, 80.6310)
    for k in range(6):
        add(
            10 + k,
            "GRB",
            f"Garbage pile uncollected for {2 + (k % 3)} days at Demo Colony Beta street {k + 1}",
            ["garbage", "sanitation"],
            base_g[0] + (k - 2) * 0.00035,
            base_g[1] + ((k % 3) - 1) * 0.0003,
            "GPS_VERIFIED" if k < 4 else "ADDRESS_CONFIRMED",
            "Demo Colony Beta (Fictional)",
            dept_mu[0],
            dept_mu[1],
            days_ago=1.2 + k * 1.4,
            status="assigned" if k == 5 else "submitted",
            priority="medium",
        )

    # 3. Drinking-water supply cluster (5 reports, fictional Demo Village Gamma)
    base_w = (16.4910, 80.6620)
    for k in range(5):
        add(
            20 + k,
            "WTR",
            f"Drinking water pipeline pressure very low in Demo Village Gamma hamlet {k + 1}",
            ["drinking_water"],
            base_w[0] + (k - 2) * 0.0004,
            base_w[1] + (k % 2) * 0.0004,
            "ADDRESS_CONFIRMED",
            "Demo Village Gamma (Fictional)",
            dept_pr[0],
            dept_pr[1],
            days_ago=0.8 + k * 1.6,
            priority="high" if k < 2 else "medium",
        )

    # 4. Streetlight failure cluster (5 reports, fictional Demo Ward Delta)
    base_s = (16.5010, 80.6200)
    for k in range(5):
        add(
            30 + k,
            "STL",
            f"Streetlight pole not glowing at night along Demo Ward Delta main road {k + 1}",
            ["streetlight"],
            base_s[0] + (k - 2) * 0.0003,
            base_s[1] - (k % 3) * 0.00035,
            "GPS_VERIFIED",
            "Demo Ward Delta (Fictional)",
            dept_mu[0],
            dept_mu[1],
            days_ago=2.0 + k * 1.8,
            priority="medium",
        )

    # 5. Sparse isolated complaints (BELOW privacy min=5 -> MUST be suppressed on heatmap!)
    add(
        40,
        "ISO",
        "Isolated pothole near fictional Demo Bus Stop Epsilon",
        ["road_damage"],
        16.5350,
        80.6750,
        "GPS_VERIFIED",
        "Demo Locality Epsilon (Fictional)",
        dept_pr[0],
        dept_pr[1],
        3.5,
    )
    add(
        41,
        "ISO",
        "Single stagnant water inspection request near Demo Clinic Zeta",
        ["stagnant_water", "public_health"],
        16.5420,
        80.6100,
        "GPS_VERIFIED",
        "Demo Locality Zeta (Fictional)",
        dept_hl[0],
        dept_hl[1],
        2.0,
        priority="high",
    )

    # 6. Missing GPS complaints (MUST NOT appear on map/clusters)
    add(
        50,
        "NOG",
        "Unlocated garbage complaint reported verbally without GPS",
        ["garbage"],
        None,
        None,
        "LOCATION_UNVERIFIED",
        "Spoken locality unverified (Fictional)",
        dept_pr[0],
        dept_pr[1],
        1.1,
    )
    add(
        51,
        "NOG",
        "Unlocated road repair request awaiting citizen location confirmation",
        ["road_damage"],
        None,
        None,
        "LOCATION_UNVERIFIED",
        "Spoken locality unverified (Fictional)",
        dept_pr[0],
        dept_pr[1],
        4.2,
    )

    return records
