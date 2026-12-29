"""Provisional SLA & stall-detection thresholds (explicitly configurable)."""

from __future__ import annotations

from dataclasses import dataclass

# Provisional default SLA days by priority (not official government citizen-charter SLAs)
DEFAULT_SLA_BY_PRIORITY: dict[str, int] = {
    "critical": 2,
    "high": 4,
    "medium": 7,
    "low": 14,
}


@dataclass(frozen=True)
class SlaPolicy:
    """Configurable thresholds for delay, update silence, approval stall, and reopen alerts."""

    missing_update_days: int = 3
    pending_approval_days: int = 2
    reopen_threshold: int = 2
    dissatisfaction_rating_max: int = 2

    def sla_days_for(self, priority: str, override_days: int | None = None) -> int:
        if override_days is not None and override_days > 0:
            return override_days
        return DEFAULT_SLA_BY_PRIORITY.get(priority, 7)
