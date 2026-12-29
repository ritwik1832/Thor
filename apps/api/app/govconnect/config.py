"""GOVCONNECT 360 configuration & strict integration safety invariants."""

from dataclasses import dataclass

SANDBOX_LABEL = "SIMULATED DEMO — NOT SUBMITTED TO GOVERNMENT"


@dataclass(frozen=True)
class GovConnectLimits:
    request_timeout_seconds: float = 15.0
    max_retries: int = 2
    circuit_breaker_threshold: int = 3
    rate_limit_per_minute: int = 20


GOVCONNECT_LIMITS = GovConnectLimits()
