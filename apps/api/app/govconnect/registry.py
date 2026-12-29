"""Central registry of GOVCONNECT 360 connectors (assisted + mock demo providers)."""

from __future__ import annotations

from functools import lru_cache

from app.govconnect.connectors.base import GovernmentPortalConnector
from app.govconnect.connectors.cpgrams import CpgramsConnector
from app.govconnect.connectors.health_department import HealthDepartmentConnector
from app.govconnect.connectors.meekosam import MeeKosamConnector
from app.govconnect.connectors.mock_cpgrams import MockCpgramsConnector
from app.govconnect.connectors.mock_health import MockHealthConnector
from app.govconnect.connectors.mock_meekosam import MockMeeKosamConnector
from app.govconnect.connectors.mock_puramithra import MockPuramithraConnector
from app.govconnect.connectors.puramithra import PuramithraConnector
from app.govconnect.connectors.sandbox import SandboxConnector


class GovConnectRegistry:
    """Thread-safe registry mapping provider codes to connector implementations."""

    def __init__(self, connectors: list[GovernmentPortalConnector]) -> None:
        self._connectors: dict[str, GovernmentPortalConnector] = {
            conn.get_capabilities().provider_code: conn for conn in connectors
        }

    def list_connectors(self) -> list[GovernmentPortalConnector]:
        return list(self._connectors.values())

    def get(self, provider_code: str) -> GovernmentPortalConnector | None:
        return self._connectors.get(provider_code.strip().lower())


@lru_cache
def get_default_registry() -> GovConnectRegistry:
    return GovConnectRegistry(
        [
            PuramithraConnector(),
            MeeKosamConnector(),
            CpgramsConnector(),
            HealthDepartmentConnector(),
            SandboxConnector(),
            MockPuramithraConnector(),
            MockMeeKosamConnector(),
            MockCpgramsConnector(),
            MockHealthConnector(),
        ]
    )
