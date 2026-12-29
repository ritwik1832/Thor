"""Supabase HTTP client & database error abstractions.

Uses httpx against Supabase REST (PostgREST), Auth, and Storage APIs so that:
- Citizen/officer requests forward their own Bearer JWT and are strictly
  governed by PostgreSQL Row Level Security (RLS).
- Trusted server-side admin operations use `service_role` explicitly and never
  leak the service role key to callers or frontend clients.
- Missing credentials fail honestly with HTTP 503 (never mocked as connected).
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
from fastapi import Depends

from app.core.config import Settings, get_settings

logger = logging.getLogger("prajavoice.database")


class DatabaseError(Exception):
    """Base error for Supabase database/auth/storage operations."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class DatabaseNotConfiguredError(DatabaseError):
    """Raised honestly when Supabase environment credentials are missing."""

    def __init__(
        self,
        message: str = (
            "Supabase credentials are not configured. Set SUPABASE_URL and "
            "SUPABASE_SERVICE_ROLE_KEY in apps/api/.env to enable database endpoints."
        ),
    ) -> None:
        super().__init__(message=message, status_code=503)


class SupabaseUnauthorizedError(DatabaseError):
    """Raised when a supplied Bearer token is invalid or expired."""

    def __init__(self, message: str = "Invalid or expired authentication token.") -> None:
        super().__init__(message=message, status_code=401)


class SupabaseClient:
    """Async Supabase API client enforcing user-scoped vs. service-role separation."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    @property
    def base_url(self) -> str:
        url = (self._settings.supabase_url or "").strip().rstrip("/")
        if not url:
            raise DatabaseNotConfiguredError()
        return url

    @property
    def public_api_key(self) -> str:
        key = (self._settings.supabase_publishable_key or "").strip()
        if key:
            return key
        # Fall back to service role key only as gateway apikey header on backend-only calls
        if self._settings.supabase_service_role_key:
            val = self._settings.supabase_service_role_key.get_secret_value().strip()
            if val:
                return val
        raise DatabaseNotConfiguredError()

    @property
    def service_role_key(self) -> str:
        if not self._settings.supabase_service_role_key:
            raise DatabaseNotConfiguredError()
        val = self._settings.supabase_service_role_key.get_secret_value().strip()
        if not val:
            raise DatabaseNotConfiguredError()
        return val

    def _make_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self._settings.supabase_timeout_seconds,
            transport=self._transport,
        )

    def _headers(
        self,
        *,
        user_token: str | None = None,
        use_service_role: bool = False,
        prefer: str | None = None,
    ) -> dict[str, str]:
        if use_service_role:
            api_key = self.service_role_key
            bearer = api_key
        else:
            api_key = self.public_api_key
            bearer = user_token or api_key

        headers = {
            "apikey": api_key,
            "Authorization": f"Bearer {bearer}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        return headers

    async def check_connectivity(self) -> str:
        """Honest readiness check against Supabase REST API."""
        if not self._settings.supabase_configured:
            return "not_configured"
        try:
            async with self._make_client() as client:
                response = await client.get(
                    "/rest/v1/departments",
                    params={"select": "id", "limit": "1"},
                    headers=self._headers(use_service_role=False),
                )
            return "reachable" if response.status_code < 500 else "unreachable"
        except httpx.HTTPError as exc:
            logger.warning("Supabase connectivity check failed: %s", exc.__class__.__name__)
            return "unreachable"

    async def get_auth_user(self, user_token: str) -> dict[str, Any]:
        """Verify a user JWT through Supabase Auth (/auth/v1/user).

        Avoids hardcoding a JWT signing algorithm or requiring a shared secret.
        """
        if not self._settings.supabase_auth_configured:
            raise DatabaseNotConfiguredError()
        try:
            async with self._make_client() as client:
                response = await client.get(
                    "/auth/v1/user",
                    headers={
                        "apikey": self.public_api_key,
                        "Authorization": f"Bearer {user_token}",
                    },
                )
        except httpx.HTTPError as exc:
            logger.error("Supabase Auth verification request failed: %s", exc.__class__.__name__)
            raise DatabaseError("Authentication service unavailable.", status_code=503) from exc

        if response.status_code in (401, 403):
            raise SupabaseUnauthorizedError()
        if response.status_code >= 400:
            raise DatabaseError(
                "Authentication verification failed.",
                status_code=response.status_code,
            )

        payload = response.json()
        if not isinstance(payload, dict) or not payload.get("id"):
            raise SupabaseUnauthorizedError("Malformed authentication user payload.")
        return payload

    async def select(
        self,
        table: str,
        *,
        params: dict[str, str],
        user_token: str | None = None,
        use_service_role: bool = False,
    ) -> list[dict[str, Any]]:
        """Execute a PostgREST SELECT query."""
        headers = self._headers(user_token=user_token, use_service_role=use_service_role)
        try:
            async with self._make_client() as client:
                response = await client.get(f"/rest/v1/{table}", params=params, headers=headers)
        except httpx.HTTPError as exc:
            logger.error("Supabase SELECT %s failed: %s", table, exc.__class__.__name__)
            raise DatabaseError("Database service unavailable.", status_code=503) from exc

        self._raise_for_postgrest_error(response, f"SELECT {table}")
        data = response.json()
        return data if isinstance(data, list) else []

    async def insert(
        self,
        table: str,
        payload: dict[str, Any] | list[dict[str, Any]],
        *,
        user_token: str | None = None,
        use_service_role: bool = False,
    ) -> list[dict[str, Any]]:
        """Execute a PostgREST INSERT returning created rows."""
        headers = self._headers(
            user_token=user_token,
            use_service_role=use_service_role,
            prefer="return=representation",
        )
        try:
            async with self._make_client() as client:
                response = await client.post(f"/rest/v1/{table}", json=payload, headers=headers)
        except httpx.HTTPError as exc:
            logger.error("Supabase INSERT %s failed: %s", table, exc.__class__.__name__)
            raise DatabaseError("Database service unavailable.", status_code=503) from exc

        self._raise_for_postgrest_error(response, f"INSERT {table}")
        data = response.json()
        return data if isinstance(data, list) else []

    async def update(
        self,
        table: str,
        payload: dict[str, Any],
        *,
        params: dict[str, str],
        user_token: str | None = None,
        use_service_role: bool = False,
    ) -> list[dict[str, Any]]:
        """Execute a PostgREST PATCH update returning updated rows."""
        headers = self._headers(
            user_token=user_token,
            use_service_role=use_service_role,
            prefer="return=representation",
        )
        try:
            async with self._make_client() as client:
                response = await client.patch(
                    f"/rest/v1/{table}",
                    params=params,
                    json=payload,
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            logger.error("Supabase UPDATE %s failed: %s", table, exc.__class__.__name__)
            raise DatabaseError("Database service unavailable.", status_code=503) from exc

        self._raise_for_postgrest_error(response, f"UPDATE {table}")
        data = response.json()
        return data if isinstance(data, list) else []

    @staticmethod
    def _raise_for_postgrest_error(response: httpx.Response, operation: str) -> None:
        if response.status_code < 400:
            return
        if response.status_code in (401, 403):
            raise DatabaseError(
                f"Access denied during {operation}.",
                status_code=response.status_code,
            )
        if response.status_code in (400, 409, 422):
            detail = ""
            try:
                body = response.json()
                detail = str(body.get("message") or body.get("hint") or "")
            except Exception:
                detail = ""
            raise DatabaseError(
                detail or f"Invalid database request during {operation}.",
                status_code=response.status_code,
            )
        logger.error("Supabase %s returned HTTP %s", operation, response.status_code)
        raise DatabaseError("Database operation failed.", status_code=502)


def get_supabase_client(settings: Settings = Depends(get_settings)) -> SupabaseClient:
    """Dependency returning a configured SupabaseClient."""
    return SupabaseClient(settings)
