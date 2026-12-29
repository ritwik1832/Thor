"""Mock Provider 2: MeeKosam — Andhra Pradesh Public Grievances (local simulator)."""

from app.govconnect.connectors.mock_base import MockGovernmentPortalConnector


class MockMeeKosamConnector(MockGovernmentPortalConnector):
    provider_code = "mock_meekosam"
    provider_name = "MeeKosam — Andhra Pradesh Public Grievances (MOCK DEMO)"
    reference_prefix = "MEE"
    official_portal_url = "https://meekosam.ap.gov.in/"
    supported_department_codes = [12, 10]
    supported_categories = [
        "road_damage",
        "road-damage",
        "drinking_water",
        "drinking-water",
        "sanitation",
        "drainage",
        "garbage",
        "garbage-collection",
        "streetlight",
        "streetlights",
        "general_civic",
    ]
    acknowledgement_template = (
        "Your rural/public-service grievance has been logged in the demonstration MeeKosam "
        "simulator and queued for department routing."
    )
