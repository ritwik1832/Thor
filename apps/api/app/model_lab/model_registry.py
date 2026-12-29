"""Complete PRAJAVOICE 360 AI model inventory, registry, approval & rollback."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.core.config import Settings
from app.model_lab.schemas import DeploymentAuditEntry, ModelInventoryEntry


def build_default_inventory(settings: Settings | None = None) -> list[ModelInventoryEntry]:
    now = datetime.now(UTC)
    gemini_model = settings.gemini_model if settings else "gemini-2.5-flash"
    vision_model = (settings.effective_vision_model or gemini_model) if settings else gemini_model
    stt_model = settings.sarvam_stt_model if settings else "saaras:v4"
    tts_model = settings.sarvam_tts_model if settings else "bulbul:v4-flash"

    return [
        ModelInventoryEntry(
            model_id="gemini-reasoning-baseline",
            model_name="Gemini Reasoning Model",
            component_type="llm",
            provider="Google Gemini (google-genai)",
            model_identifier=gemini_model,
            current_configuration="temperature=0.1, structured JSON schema",
            input_types=["text"],
            output_types=["structured_json"],
            evaluation_status="not_evaluated_live",
            fine_tuning_available=True,
            fine_tuning_notes="Requires Vertex AI GCP project, region, GCS bucket & billing.",
            known_limitations=["Live GEMINI_API_KEY previously returned ClientError."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="gemini-embedding-deferred",
            model_name="Gemini Embedding Model",
            component_type="embedding",
            provider="Google Gemini",
            model_identifier="deferred-unconfigured",
            current_configuration="Dimension intentionally deferred in migration 000200",
            input_types=["text"],
            output_types=["float_vector"],
            evaluation_status="deferred",
            fine_tuning_available=False,
            fine_tuning_notes="Embedding dimension must be confirmed before pgvector indexing.",
            known_limitations=[
                "Not yet active; semantic duplicate detection uses lexical fallback."
            ],
            status="BASELINE",
            deployment_status="inactive",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="gemini-vision-baseline",
            model_name="Gemini Vision Model",
            component_type="vision",
            provider="Google Gemini (google-genai)",
            model_identifier=vision_model,
            current_configuration="EXIF-stripped JPEG/PNG/WebP -> Part.from_bytes",
            input_types=["image", "text"],
            output_types=["structured_json"],
            evaluation_status="not_evaluated_live",
            fine_tuning_available=True,
            fine_tuning_notes="Multimodal SFT supported on Vertex AI with gs:// image URIs.",
            known_limitations=["Daylight photos cannot prove nighttime streetlight status."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="sarvam-saaras-stt",
            model_name="Sarvam Saaras v4 STT",
            component_type="stt",
            provider="Sarvam AI",
            model_identifier=stt_model,
            current_configuration="Realtime WebSocket PCM16 16kHz fast codemix",
            input_types=["audio_pcm16"],
            output_types=["transcript_partial", "transcript_final", "language_code"],
            evaluation_status="not_evaluated_live",
            fine_tuning_available=False,
            fine_tuning_notes="Managed external STT API; not trainable locally.",
            known_limitations=["Real human Telugu/English WER test audio pending."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="sarvam-bulbul-tts",
            model_name="Sarvam Bulbul v4 Flash TTS",
            component_type="tts",
            provider="Sarvam AI",
            model_identifier=tts_model,
            current_configuration="REST synthesis, max 2500 chars",
            input_types=["text", "language_code"],
            output_types=["audio_wav_base64"],
            evaluation_status="not_evaluated_live",
            fine_tuning_available=False,
            fine_tuning_notes="Managed external TTS API; not trainable locally.",
            known_limitations=["SARVAM_TTS_*_SPEAKER env vars currently empty."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="agent-issue-understanding",
            model_name="Issue Understanding Agent (Agent 2)",
            component_type="agent",
            provider="Internal Rules + Gemini",
            model_identifier="deterministic-v1 + gemini",
            current_configuration="Multi-issue structured extraction",
            input_types=["transcript"],
            output_types=["IssueExtractionOutput"],
            evaluation_status="baseline_ready",
            fine_tuning_available=True,
            fine_tuning_notes="High-value candidate for SFT on reviewed multi-issue transcripts.",
            known_limitations=[
                "Deterministic fallback covers common Telugu/English patterns only."
            ],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="agent-jurisdiction-routing",
            model_name="Jurisdiction & Department Agent (Agent 3)",
            component_type="agent",
            provider="Deterministic PostGIS + Provisional Mapping",
            model_identifier="postgis-deterministic-v1",
            current_configuration="ST_Contains/ST_Within — NEVER LLM boundary guessing",
            input_types=["coordinates", "categories"],
            output_types=["JurisdictionOutput"],
            evaluation_status="baseline_ready",
            fine_tuning_available=False,
            fine_tuning_notes=(
                "Must remain deterministic over verified GIS data — never fine-tuned."
            ),
            known_limitations=["Official boundary polygons not yet loaded in remote DB."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="agent-community-intel",
            model_name="Community Intelligence Agent (Agent 4)",
            component_type="agent",
            provider="Projected UTM DBSCAN + Multi-Factor Scorer",
            model_identifier="community-geo-v1.0.0",
            current_configuration="EPSG:32644 eps=350m min_samples=3 privacy_min=5",
            input_types=["ComplaintRecord[]"],
            output_types=["ComplaintCluster[]", "DuplicateLinkRecord[]"],
            evaluation_status="baseline_ready",
            fine_tuning_available=False,
            fine_tuning_notes="Algorithmic thresholds tuned via threshold_optimizer, not SFT.",
            known_limitations=["Uses lexical fallback until pgvector embedding dim is confirmed."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="agent-health-risk",
            model_name="Public Health Risk Agent (Agent 5)",
            component_type="agent",
            provider="Deterministic Environmental Screening",
            model_identifier="health-signal-v1",
            current_configuration="Non-diagnostic screening, human_review_required=True",
            input_types=["ExtractedIssue[]", "transcript"],
            output_types=["HealthRiskOutput"],
            evaluation_status="baseline_ready",
            fine_tuning_available=False,
            fine_tuning_notes="Safety-critical rules must remain deterministic & human-reviewed.",
            known_limitations=["Does not diagnose diseases or declare outbreaks."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="agent-resolution-monitoring",
            model_name="Resolution Monitoring Agent (Agent 7)",
            component_type="agent",
            provider="Deterministic SLA & FSM Engine",
            model_identifier="monitoring-fsm-v1",
            current_configuration="8 signals, closure requires officer confirmation + evidence",
            input_types=["MonitoredComplaint"],
            output_types=["MonitoringCaseAssessment"],
            evaluation_status="baseline_ready",
            fine_tuning_available=False,
            fine_tuning_notes="State transitions and SLA checks remain strictly deterministic.",
            known_limitations=["Default SLA values are provisional, not official charters."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
        ModelInventoryEntry(
            model_id="agent-govconnect",
            model_name="Government Integration Agent (Agent 8)",
            component_type="agent",
            provider="GOVCONNECT 360 Mock/Assisted Gateway",
            model_identifier="govconnect-mock-v1",
            current_configuration="Explicit consent gate + simulated DEMO references",
            input_types=["ComplaintPackage", "citizen_consent"],
            output_types=["SubmissionResult"],
            evaluation_status="baseline_ready",
            fine_tuning_available=False,
            fine_tuning_notes="Consent and submission gates must remain deterministic code.",
            known_limitations=["No official government portal API credentials configured."],
            status="ACTIVE",
            deployment_status="active",
            created_at=now,
        ),
    ]


class ModelRegistry:
    """In-memory versioned registry with safe approve, activate, and rollback audit trail."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._models: dict[str, ModelInventoryEntry] = {
            m.model_id: m for m in build_default_inventory(settings)
        }
        self._audit: list[DeploymentAuditEntry] = []
        self._previous_active: dict[str, str] = {}

    def list_models(self) -> list[ModelInventoryEntry]:
        return list(self._models.values())

    def get(self, model_id: str) -> ModelInventoryEntry | None:
        return self._models.get(model_id)

    def register_candidate(self, entry: ModelInventoryEntry) -> ModelInventoryEntry:
        self._models[entry.model_id] = entry
        return entry

    def approve(
        self, model_id: str, *, actor_id: str, notes: str = ""
    ) -> ModelInventoryEntry | None:
        m = self._models.get(model_id)
        if m is None:
            return None
        m.status = "APPROVED"
        self._audit.append(
            DeploymentAuditEntry(
                audit_id=str(uuid.uuid4()),
                model_id=model_id,
                action="approved",
                actor_id=actor_id,
                notes=notes,
                occurred_at=datetime.now(UTC),
            )
        )
        return m

    def activate(
        self, model_id: str, *, actor_id: str, notes: str = ""
    ) -> ModelInventoryEntry | None:
        m = self._models.get(model_id)
        if m is None:
            return None
        if m.status not in ("APPROVED", "ACTIVE", "BASELINE"):
            raise ValueError(
                f"Model '{model_id}' must be APPROVED before activation (current: {m.status})."
            )
        # Track previous active model of the same component_type for immediate rollback
        prev_id: str | None = None
        for other in self._models.values():
            if (
                other.component_type == m.component_type
                and other.deployment_status == "active"
                and other.model_id != model_id
            ):
                prev_id = other.model_id
                other.deployment_status = "inactive"
                self._previous_active[m.component_type] = other.model_id
        m.status = "ACTIVE"
        m.deployment_status = "active"
        self._audit.append(
            DeploymentAuditEntry(
                audit_id=str(uuid.uuid4()),
                model_id=model_id,
                action="activated",
                previous_active_model_id=prev_id,
                actor_id=actor_id,
                notes=notes,
                occurred_at=datetime.now(UTC),
            )
        )
        return m

    def rollback(
        self,
        *,
        component_type: str = "llm",
        actor_id: str,
        notes: str = "",
    ) -> ModelInventoryEntry | None:
        prev_id = self._previous_active.get(component_type)
        if not prev_id or prev_id not in self._models:
            return None
        curr_id: str | None = None
        for other in self._models.values():
            if other.component_type == component_type and other.deployment_status == "active":
                curr_id = other.model_id
                other.deployment_status = "rolled_back"
                other.status = "ROLLED_BACK"
        target = self._models[prev_id]
        target.deployment_status = "active"
        target.status = "ACTIVE"
        self._audit.append(
            DeploymentAuditEntry(
                audit_id=str(uuid.uuid4()),
                model_id=target.model_id,
                action="rolled_back",
                previous_active_model_id=curr_id,
                actor_id=actor_id,
                notes=notes,
                occurred_at=datetime.now(UTC),
            )
        )
        return target

    def list_audit(self) -> list[DeploymentAuditEntry]:
        return list(self._audit)
