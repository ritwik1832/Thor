"""Mock Provider 1: Puramithra — Municipal Administration (local simulator)."""

from app.govconnect.connectors.mock_base import MockGovernmentPortalConnector


class MockPuramithraConnector(MockGovernmentPortalConnector):
    provider_code = "mock_puramithra"
    provider_name = "Puramithra — Municipal Administration (MOCK DEMO)"
    reference_prefix = "PUR"
    official_portal_url = "https://emunicipal.ap.gov.in/"
    supported_department_codes = [10]
    supported_categories = [
        "garbage",
        "garbage-collection",
        "drainage",
        "sewage",
        "road_damage",
        "road-damage",
        "streetlight",
        "streetlights",
        "drinking_water",
        "drinking-water",
        "sanitation",
    ]
    acknowledgement_template = (
        "Your municipal complaint has been received by the demonstration Puramithra system "
        "and is awaiting simulated review."
    )
