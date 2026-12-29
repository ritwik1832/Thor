"""Mock Provider 4: Public Health Grievance Simulator (local simulator)."""

from app.govconnect.connectors.mock_base import MockGovernmentPortalConnector


class MockHealthConnector(MockGovernmentPortalConnector):
    provider_code = "mock_health"
    provider_name = "Public Health Grievance Simulator (MOCK DEMO)"
    reference_prefix = "HLT"
    official_portal_url = "https://hmfw.ap.gov.in/"
    supported_department_codes = [25]
    supported_categories = [
        "stagnant_water",
        "stagnant-water",
        "sanitation",
        "sewage",
        "drainage",
        "public_health",
        "public-health-inspection",
    ]
    acknowledgement_template = (
        "Your environmental sanitation inspection request has been logged by the Public Health "
        "Grievance Simulator for official human review (not a medical diagnosis)."
    )
