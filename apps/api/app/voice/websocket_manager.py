"""In-memory WebSocket voice session manager with TTL-safe concurrency & rate limiting.

Never stores raw audio or access tokens. Tracks only user IDs, opaque session IDs,
and monotonic timestamps so orphaned sessions auto-expire and never permanently
lock out a citizen.
"""

from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque
from uuid import UUID

from app.voice.config import VOICE_LIMITS, VoiceLimits


class SessionLimitError(RuntimeError):
    """Raised when a user exceeds concurrent session or rate limits."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class VoiceSessionManager:
    """Enforces per-user concurrent stream caps, stale-slot expiry, and rate limits."""

    def __init__(self, limits: VoiceLimits = VOICE_LIMITS) -> None:
        self._limits = limits
        self._active_sessions: dict[UUID, dict[str, float]] = defaultdict(dict)
        self._recent_starts: dict[UUID, deque[float]] = defaultdict(deque)

    def _prune_stale(self, user_id: UUID, now: float) -> None:
        ttl = self._limits.max_session_seconds + 15.0
        sessions = self._active_sessions.get(user_id)
        if not sessions:
            return
        stale_ids = [sid for sid, started in sessions.items() if (now - started) > ttl]
        for sid in stale_ids:
            sessions.pop(sid, None)
        if not sessions:
            self._active_sessions.pop(user_id, None)

    def acquire(self, user_id: UUID) -> str:
        """Reserve a voice stream slot and return its opaque session handle."""
        now = time.monotonic()
        self._prune_stale(user_id, now)

        history = self._recent_starts[user_id]
        while history and (now - history[0]) > 60.0:
            history.popleft()

        if len(history) >= self._limits.max_sessions_per_minute:
            raise SessionLimitError(
                "rate_limited",
                "Too many voice sessions started recently. Please wait a minute and try again.",
            )
        if len(self._active_sessions[user_id]) >= self._limits.max_concurrent_sessions_per_user:
            raise SessionLimitError(
                "session_limit_reached",
                "An active voice session is already running. Stop it before starting another.",
            )

        session_id = uuid.uuid4().hex
        history.append(now)
        self._active_sessions[user_id][session_id] = now
        return session_id

    def release(self, user_id: UUID, session_id: str | None = None) -> None:
        """Release a reserved voice stream slot idempotently."""
        sessions = self._active_sessions.get(user_id)
        if not sessions:
            return
        if session_id is not None:
            sessions.pop(session_id, None)
        else:
            # Backward-compatible pop for callers without explicit session handle
            oldest_key = next(iter(sessions))
            sessions.pop(oldest_key, None)
        if not sessions:
            self._active_sessions.pop(user_id, None)

    def active_count(self, user_id: UUID) -> int:
        self._prune_stale(user_id, time.monotonic())
        return len(self._active_sessions.get(user_id, {}))


voice_session_manager = VoiceSessionManager()
