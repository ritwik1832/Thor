"""HMAC-SHA256 webhook signature verification for GOVCONNECT 360 status events."""

from __future__ import annotations

import hashlib
import hmac


def compute_webhook_signature(secret: str, raw_body: bytes) -> str:
    """Compute hex HMAC-SHA256 signature over raw webhook request bytes."""
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def verify_webhook_signature(
    *,
    secret: str | None,
    raw_body: bytes,
    provided_signature: str | None,
) -> bool:
    """Constant-time HMAC-SHA256 verification. Rejects unsigned requests when secret unset."""
    if not secret or not secret.strip() or not provided_signature:
        return False
    expected = compute_webhook_signature(secret.strip(), raw_body)
    provided = provided_signature.strip().removeprefix("sha256=")
    return hmac.compare_digest(expected, provided)
