"""Comprehensive tests for Phase 7 Community Intelligence & Geographic AI."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agents.community_intelligence import run_community_intelligence
from app.agents.schemas import ExistingComplaintSample
from app.community.config import CommunityConfig, resolve_utm_epsg
from app.community.demo_data import build_synthetic_demo_complaints
from app.community.geography.geographic_clustering import cluster_complaints_dbscan
from app.community.geography.heatmap_service import build_aggregated_heatmap
from app.community.geography.jurisdiction_resolver import resolve_jurisdiction
from app.community.geography.location_validator import validate_location
from app.community.geography.spatial_queries import (
    find_nearby_complaints,
    haversine_meters,
    project_wgs84_to_utm,
    unproject_utm_to_wgs84,
)
from app.community.intelligence.duplicate_detector import (
    detect_duplicate_links,
    score_complaint_pair,
)
from app.community.intelligence.trend_analyzer import analyze_trends
from app.community.schemas import ComplaintRecord, JurisdictionBoundaryPolygon
from app.community.service import CommunityIntelligenceService, get_community_service
from app.core.config import Settings, get_settings
from app.core.database import SupabaseClient, get_supabase_client
from app.main import create_app

CITIZEN_ID = "11111111-1111-4111-8111-111111111111"
OFFICER_ID = "22222222-2222-4222-8222-222222222222"


def _make_api_client() -> TestClient:
    settings = Settings(
        _env_file=None,
        app_env="test",
        log_level="WARNING",
        supabase_url="https://example.supabase.co",
        supabase_publishable_key="sb_test",
        supabase_service_role_key="service-role-test",
    )
    users = {
        "citizen-tok": (CITIZEN_ID, "citizen"),
        "officer-tok": (OFFICER_ID, "officer"),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        tok = request.headers.get("Authorization", "").removeprefix("Bearer ")
        uid, role = users.get(tok, ("", ""))
        if not uid:
            return httpx.Response(401)
        if request.url.path == "/auth/v1/user":
            return httpx.Response(200, json={"id": uid})
        if request.url.path == "/rest/v1/profiles":
            return httpx.Response(200, json=[{"id": uid, "role": role, "is_active": True}])
        return httpx.Response(404)

    fresh_svc = CommunityIntelligenceService()
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_community_service] = lambda: fresh_svc
    app.dependency_overrides[get_supabase_client] = lambda: SupabaseClient(
        settings, transport=httpx.MockTransport(handler)
    )
    return TestClient(app)


# 1–3. Location validation, missing GPS, precision downgrades, invalid coords
def test_location_validation_and_precision_rules() -> None:
    missing = validate_location(latitude=None, longitude=None, locality_name="Demo Village")
    assert not missing.is_valid
    assert missing.location_precision == "LOCATION_UNVERIFIED"
    assert not missing.usable_for_exact_jurisdiction
    assert missing.voice_follow_up_te is not None

    bad_bounds = validate_location(latitude=120.0, longitude=80.6, gps_permission_granted=True)
    assert not bad_bounds.is_valid

    nan_pt = validate_location(latitude=math.nan, longitude=80.6, gps_permission_granted=True)
    assert not nan_pt.is_valid

    null_island = validate_location(latitude=0.0, longitude=0.0, gps_permission_granted=True)
    assert not null_island.is_valid

    # Without explicit GPS consent, GPS_VERIFIED is downgraded
    downgraded = validate_location(
        latitude=16.5062,
        longitude=80.6480,
        location_precision="GPS_VERIFIED",
        gps_permission_granted=False,
    )
    assert downgraded.is_valid
    assert downgraded.location_precision == "LOCALITY_APPROXIMATE"
    assert not downgraded.usable_for_exact_jurisdiction

    verified = validate_location(
        latitude=16.5062,
        longitude=80.6480,
        location_precision="GPS_VERIFIED",
        gps_permission_granted=True,
    )
    assert verified.usable_for_exact_jurisdiction


# 4. Jurisdiction lookup (no fabricated boundaries)
def test_jurisdiction_resolver_never_fabricates_boundaries() -> None:
    unavailable = resolve_jurisdiction(
        latitude=16.5062,
        longitude=80.6480,
        location_precision="GPS_VERIFIED",
        boundaries=[],
    )
    assert not unavailable.resolved
    assert unavailable.status == "boundary_unavailable"

    poly = JurisdictionBoundaryPolygon(
        id="jur-1",
        code="SYN-AP-01",
        name_en="Synthetic Test Ward",
        classification="urban",
        is_verified_official=False,
        is_synthetic=True,
        outer_ring=[(80.64, 16.50), (80.66, 16.50), (80.66, 16.52), (80.64, 16.52), (80.64, 16.50)],
    )
    # Approximate location refused for exact boundary match
    approx = resolve_jurisdiction(
        latitude=16.51,
        longitude=80.65,
        location_precision="LOCALITY_APPROXIMATE",
        boundaries=[poly],
    )
    assert not approx.resolved
    assert approx.status == "unverified_location_precision"

    matched = resolve_jurisdiction(
        latitude=16.51,
        longitude=80.65,
        location_precision="GPS_VERIFIED",
        boundaries=[poly],
    )
    assert matched.resolved
    assert matched.is_synthetic
    assert matched.status == "synthetic_boundary_match"


# 5. Spatial distance & UTM projection roundtrip + EPSG:4326 rejection
def test_utm_projection_roundtrip_and_epsg4326_rejected() -> None:
    assert resolve_utm_epsg(16.5062, 80.6480) == 32644
    e, n = project_wgs84_to_utm(16.5062, 80.6480, "EPSG:32644")
    lat2, lng2 = unproject_utm_to_wgs84(e, n, "EPSG:32644")
    assert abs(lat2 - 16.5062) < 1e-6
    assert abs(lng2 - 80.6480) < 1e-6

    cfg_bad = CommunityConfig(projected_crs="EPSG:4326")
    with pytest.raises(ValueError, match="EPSG:4326"):
        cfg_bad.validated_projected_srid()

    with pytest.raises(ValueError, match="EPSG:4326"):
        project_wgs84_to_utm(16.5, 80.6, "EPSG:4326")

    dist = haversine_meters(16.5062, 80.6480, 16.5071, 80.6480)
    assert 95.0 < dist < 105.0


# 6–7 & 12. DBSCAN clustering, category-specific separation, reproducibility, edge cases
def test_dbscan_clustering_category_specific_and_reproducible() -> None:
    demo = build_synthetic_demo_complaints(anchor=datetime(2026, 12, 29, 12, 0, tzinfo=UTC))
    clusters_a, isolated_a, crs = cluster_complaints_dbscan(
        demo, eps_meters=350.0, min_samples=3, privacy_min_reports=5
    )
    clusters_b, _, _ = cluster_complaints_dbscan(
        demo, eps_meters=350.0, min_samples=3, privacy_min_reports=5
    )
    assert crs == "EPSG:32644"
    assert [c.cluster_id for c in clusters_a] == [c.cluster_id for c in clusters_b]

    visible = [c for c in clusters_a if not c.is_suppressed_for_privacy]
    cats = {c.category for c in visible}
    assert {"drainage", "garbage", "drinking_water", "streetlight"}.issubset(cats)
    # Isolated complaints remain unclustered (not forced into a hotspot)
    assert "demo-cmp-040" in isolated_a
    assert "demo-cmp-041" in isolated_a
    # Missing GPS complaints are excluded from both clusters & isolated geolocated list
    assert "demo-cmp-050" not in isolated_a


def test_dbscan_refuses_mixing_demo_and_live() -> None:
    now = datetime.now(UTC)
    mixed = [
        ComplaintRecord(
            id="a",
            reference_code="A",
            description="d",
            categories=["drainage"],
            latitude=16.5,
            longitude=80.6,
            location_precision="GPS_VERIFIED",
            created_at=now,
            is_simulated=True,
        ),
        ComplaintRecord(
            id="b",
            reference_code="B",
            description="d",
            categories=["drainage"],
            latitude=16.5,
            longitude=80.6,
            location_precision="GPS_VERIFIED",
            created_at=now,
            is_simulated=False,
        ),
    ]
    with pytest.raises(ValueError, match="mix simulated and live"):
        cluster_complaints_dbscan(mixed)


def test_nearby_search_excludes_unverified_and_respects_radius() -> None:
    demo = build_synthetic_demo_complaints(anchor=datetime(2026, 12, 29, 12, 0, tzinfo=UTC))
    nearby = find_nearby_complaints(
        latitude=16.5062,
        longitude=80.6480,
        complaints=demo,
        radius_meters=250.0,
        category="drainage",
        is_simulated=True,
    )
    assert len(nearby) >= 5
    assert all(m.distance_meters <= 250.0 for m in nearby)
    assert all(m.complaint_id != "demo-cmp-050" for m in nearby)


# 8–9. Duplicate detection, semantic vector scoring, relationship separation
def test_duplicate_detection_separates_relationships_and_supports_pgvector_cosine() -> None:
    now = datetime.now(UTC)
    a = ComplaintRecord(
        id="c1",
        reference_code="R1",
        description="Drainage blocked near government school overflowing water",
        categories=["drainage"],
        latitude=16.5062,
        longitude=80.6480,
        location_precision="GPS_VERIFIED",
        created_at=now,
        is_simulated=True,
        embedding=[0.9, 0.1, 0.0],
    )
    b = ComplaintRecord(
        id="c2",
        reference_code="R2",
        description="Drainage blocked near government school overflowing water",
        categories=["drainage"],
        latitude=16.5064,
        longitude=80.6482,
        location_precision="GPS_VERIFIED",
        created_at=now - timedelta(hours=4),
        is_simulated=True,
        embedding=[0.89, 0.11, 0.0],
    )
    c_rel = ComplaintRecord(
        id="c3",
        reference_code="R3",
        description="Sewage overflow near government school gate",
        categories=["sewage"],
        latitude=16.5065,
        longitude=80.6481,
        location_precision="GPS_VERIFIED",
        created_at=now - timedelta(hours=10),
        is_simulated=True,
    )
    c_ind = ComplaintRecord(
        id="c4",
        reference_code="R4",
        description="Streetlight pole broken near bus stand",
        categories=["streetlight"],
        latitude=16.5063,
        longitude=80.6481,
        location_precision="GPS_VERIFIED",
        created_at=now - timedelta(hours=2),
        is_simulated=True,
    )

    dup = score_complaint_pair(a, b)
    assert dup.relationship_type == "duplicate_report"
    assert dup.semantic_method == "pgvector_cosine"
    assert dup.auto_merged is False

    rel = score_complaint_pair(a, c_rel)
    assert rel.relationship_type == "related_incident"
    assert rel.semantic_method == "lexical_fallback"

    ind = score_complaint_pair(a, c_ind)
    assert ind.relationship_type == "independent_same_locality"

    links = detect_duplicate_links([a, b, c_rel, c_ind])
    assert any(lk.relationship_type == "duplicate_report" for lk in links)
    assert not any(lk.relationship_type == "independent_same_locality" for lk in links)


# 10–11. Equal-period trends & recurring problem detection
def test_temporal_trends_equal_periods_and_recurring() -> None:
    anchor = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
    demo = build_synthetic_demo_complaints(anchor=anchor)
    tr = analyze_trends(demo, dataset="demo", window_days=7, now=anchor)
    assert tr.window_days == 7
    assert (tr.current_period_end - tr.current_period_start) == (
        tr.previous_period_end - tr.previous_period_start
    )
    assert tr.observation_count == tr.current_count + tr.previous_count
    assert "population denominators" in tr.completeness_note.lower()
    assert any(r["category"] == "drainage" for r in tr.recurring_issues)


# 13–14. Privacy threshold enforcement & exact coordinate suppression
def test_heatmap_enforces_privacy_threshold_and_hides_pii() -> None:
    demo = build_synthetic_demo_complaints(anchor=datetime(2026, 12, 29, 12, 0, tzinfo=UTC))
    hm = build_aggregated_heatmap(demo, dataset="demo", privacy_min_reports=5)
    assert hm.is_simulated is True
    assert hm.demo_banner is not None
    assert hm.suppressed_cell_count >= 2  # Isolated demo localities Epsilon & Zeta suppressed
    for cell in hm.cells:
        assert cell.distinct_report_count >= 5
        dumped = cell.model_dump()
        for forbidden in ("citizen_id", "phone", "name", "transcript", "complaint_ids"):
            assert forbidden not in dumped


# 15–19. API RBAC, demo/live separation, dashboard data accuracy
def test_api_rbac_demo_live_separation_and_review_workflow() -> None:
    client = _make_api_client()

    # Unauthenticated rejected
    assert client.get("/api/v1/community/heatmap").status_code == 401

    # Citizen cannot access staff intelligence endpoints
    assert (
        client.get(
            "/api/v1/community/overview", headers={"Authorization": "Bearer citizen-tok"}
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/community/clusters", headers={"Authorization": "Bearer citizen-tok"}
        ).status_code
        == 403
    )
    # Citizen CAN view privacy-aggregated heatmap (>=5 distinct reports only)
    hm_res = client.get(
        "/api/v1/community/heatmap?dataset=demo",
        headers={"Authorization": "Bearer citizen-tok"},
    )
    assert hm_res.status_code == 200
    assert hm_res.json()["privacy_min_reports"] >= 5

    # Officer accesses demo overview + live overview cleanly separated
    ov_demo = client.get(
        "/api/v1/community/overview?dataset=demo",
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert ov_demo.status_code == 200
    assert ov_demo.json()["is_simulated"] is True
    assert ov_demo.json()["total_reports"] > 0

    ov_live = client.get(
        "/api/v1/community/overview?dataset=live",
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert ov_live.status_code == 200
    assert ov_live.json()["is_simulated"] is False
    assert ov_live.json()["total_reports"] == 0  # Honest empty live state

    # Officer cluster list + review
    clusters_res = client.get(
        "/api/v1/community/clusters?dataset=demo",
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert clusters_res.status_code == 200
    clusters = clusters_res.json()
    assert len(clusters) >= 3
    cid = clusters[0]["cluster_id"]

    rev_res = client.post(
        f"/api/v1/community/clusters/{cid}/review?dataset=demo",
        json={"review_status": "confirmed", "notes": "Field crew dispatched"},
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["review_status"] == "confirmed"

    # Department analytics labeled as recommendations
    deps = client.get(
        "/api/v1/community/departments/analytics?dataset=demo",
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert deps.status_code == 200
    assert all("RECOMMENDATION" in d["recommendation_label"] for d in deps.json())

    # Analyze run endpoint
    run_res = client.post(
        "/api/v1/community/analyze",
        json={"dataset": "demo", "window_days": 30, "eps_meters": 350.0, "min_samples": 3},
        headers={"Authorization": "Bearer officer-tok"},
    )
    assert run_res.status_code == 200
    assert run_res.json()["projected_crs"] == "EPSG:32644"


# 20. Upgraded Agent 4 integration
def test_agent4_uses_phase7_tools_and_never_auto_merges() -> None:
    samples = [
        ExistingComplaintSample(
            id="s1",
            reference_code="REF-1",
            description="Drainage blocked near school lane overflowing",
            latitude=16.5063,
            longitude=80.6481,
            categories=["drainage"],
        ),
        ExistingComplaintSample(
            id="s2",
            reference_code="REF-2",
            description="Drainage blocked near school lane water logging",
            latitude=16.5064,
            longitude=80.6480,
            categories=["drainage"],
        ),
    ]
    out = run_community_intelligence(
        description="Drainage blocked near school lane",
        categories=["drainage"],
        latitude=16.5062,
        longitude=80.6480,
        existing_complaints=samples,
    )
    assert out.auto_merged is False
    assert out.cluster_detected is True
    assert len(out.duplicate_candidates) == 2
    assert "duplicate_report" in out.duplicate_candidates[0].explanation or (
        "related_incident" in out.duplicate_candidates[0].explanation
    )
