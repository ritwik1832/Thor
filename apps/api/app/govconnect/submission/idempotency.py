"""Idempotency key generation & duplicate submission prevention."""

from __future__ import annotations

import hashlib


def build_idempotency_key(complaint_id: str, provider_code: str, citizen_id: str) -> str:
    digest = hashlib.sha256(f"{complaint_id}:{provider_code}:{citizen_id}".encode()).hexdigest()[
        :24
    ]
    return f"gc-{provider_code}-{digest}"


class IdempotencyStore:
    """Prevents duplicate submissions for identical complaint + provider pairs."""

    def __init__(self) -> None:
        self._completed: dict[str, dict] = {}

    def get(self, key: str) -> dict | None:
        return self._completed.get(key)

    def record(self, key: str, result_dump: dict) -> None:
        self._completed[key] = result_dump
