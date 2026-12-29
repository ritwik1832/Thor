"""In-memory WebSocket voice session manager with concurrency & rate limiting.

Never stores raw audio or access tokens. Tracks only user IDs, timestamps, and counts.
"""

from __future__ import annotations

import time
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
    """Enforces per-user concurrent stream caps and sliding-window rate limits."""

    def __init__(self, limits: VoiceLimits = VOICE_LIMITS) -> None:
        self._limits = limits
        self._active_counts: dict[UUID, int] = defaultdict(int)
        self._recent_starts: dict[UUID, deque[float]] = defaultdict(deque)

    def acquire(self, user_id: UUID) -> None:
        """Reserve a voice stream slot or raise SessionLimitError."""
        now = time.monotonic()
        history = self._recent_starts[user_id]
        while history and (now - history[0]) > 60.0:
            history.popleft()

        if len(history) >= self._limits.max_sessions_per_minute:
            raise SessionLimitError(
                "rate_limited",
                "Too many voice sessions started recently. Please wait a minute and try again.",
            )
        if self._active_counts[user_id] >= self._limits.max_concurrent_sessions_per_user:
            raise SessionLimitError(
                "session_limit_reached",
                "An active voice session is already running. Stop it before starting another.",
            )

        history.append(now)
        self._active_counts[user_id] += 1

    def release(self, user_id: UUID) -> None:
        """Release a reserved voice stream slot cleanly."""
        if self._active_counts.get(user_id, 0) <= 1:
            self._active_counts.pop(user_id, None)
        else:
            self._active_counts[user_id] -= 1

    def active_count(self, user_id: UUID) -> int:
        return self._active_counts.get(user_id, 0)


voice_session_manager = VoiceSessionManager()
