"""Static verification tests for Supabase SQL migrations and security invariants.

Note: These tests verify the migration SQL files directly. Live database execution
tests live under `infra/supabase/tests/database/` (pgTAP) for execution once
Docker or a Supabase project is connected.
"""

import re
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "infra" / "supabase" / "migrations"
REQUIRED_TABLES = [
    "profiles",
    "officers",
    "departments",
    "service_catalog",
    "jurisdiction_boundaries",
    "complaints",
    "complaint_issues",
    "complaint_assignments",
    "complaint_history",
    "duplicate_links",
    "work_orders",
    "approvals",
    "risk_assessments",
    "agent_runs",
    "audit_logs",
    "voice_sessions",
    "evidence_files",
    "knowledge_documents",
    "document_chunks",
]


def _all_migration_sql() -> str:
    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    assert len(files) >= 5, f"Expected at least 5 migration files, found {len(files)}"
    return "\n".join(path.read_text(encoding="utf-8") for path in files)


def test_all_19_required_tables_are_created_with_rls_enabled() -> None:
    sql = _all_migration_sql()
    for table in REQUIRED_TABLES:
        assert re.search(rf"CREATE TABLE\s+public\.{table}\b", sql, re.IGNORECASE), (
            f"Missing CREATE TABLE public.{table}"
        )
        assert re.search(
            rf"ALTER TABLE\s+public\.{table}\s+ENABLE ROW LEVEL SECURITY",
            sql,
            re.IGNORECASE,
        ), f"Missing ENABLE ROW LEVEL SECURITY for public.{table}"


def _strip_sql_comments(sql: str) -> str:
    return re.sub(r"--[^\n]*", "", sql)


def test_no_unrestricted_using_true_policies() -> None:
    sql = _strip_sql_comments(_all_migration_sql())
    assert not re.search(r"USING\s*\(\s*true\s*\)", sql, re.IGNORECASE), (
        "Found forbidden unrestricted USING (true) RLS policy"
    )
    assert not re.search(r"WITH CHECK\s*\(\s*true\s*\)", sql, re.IGNORECASE), (
        "Found forbidden unrestricted WITH CHECK (true) policy"
    )


def test_security_definer_functions_lock_search_path() -> None:
    sql = _all_migration_sql()
    # Check every SECURITY DEFINER block declares SET search_path before AS $$
    for match in re.finditer(r"CREATE OR REPLACE FUNCTION\s+([\w.]+)\(", sql):
        fn_name = match.group(1)
        snippet = sql[match.start() : match.start() + 900]
        header = snippet.split("AS $$", 1)[0]
        if "SECURITY DEFINER" in header.upper():
            assert "SET search_path" in header, (
                f"SECURITY DEFINER function {fn_name} missing explicit SET search_path"
            )


def test_postgis_gist_indexes_and_deferred_pgvector_dimension() -> None:
    sql = _all_migration_sql()
    assert "CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA extensions" in sql
    assert "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions" in sql
    assert "USING GIST (geom)" in sql
    assert "USING GIST (location_point)" in sql
    # Must NOT arbitrarily assume a fixed vector(<dim>) column yet
    assert not re.search(r"\bvector\s*\(\s*\d+\s*\)", sql, re.IGNORECASE), (
        "Embedding vector dimension must not be hardcoded before model confirmation"
    )


def test_governance_and_privacy_constraints_present() -> None:
    sql = _all_migration_sql()
    assert "is_confirmed_diagnosis = false" in sql
    assert "chk_work_order_approval_required" in sql
    assert "chk_work_order_official_issue_requires_approval" in sql
    assert "chk_voice_transcript_requires_consent" in sql
    assert "chk_voice_raw_audio_requires_expiry" in sql
    assert "'complaint-evidence'" in sql
    assert "false,\n    10485760" in sql
    assert "prevent_audit_mutation" in sql
    assert "'provisional'" in sql
    for dept_code in ("10,", "12,", "25,"):
        assert dept_code in sql
