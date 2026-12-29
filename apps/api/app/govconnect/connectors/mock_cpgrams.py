"""Mock Provider 3: CPGRAMS — Central Public Grievances (local simulator)."""

from app.govconnect.connectors.mock_base import MockGovernmentPortalConnector


class MockCpgramsConnector(MockGovernmentPortalConnector):
    provider_code = "mock_cpgrams"
    provider_name = "CPGRAMS — Central Public Grievances (MOCK DEMO)"
    reference_prefix = "CPG"
    official_portal_url = "https://pgportal.gov.in/"
    supported_department_codes = [10, 12, 25]
    supported_categories = [
        "public_health",
        "public-health-inspection",
        "sanitation",
        "drinking_water",
        "drinking-water",
        "road_damage",
        "road-damage",
        "general_civic",
    ]
    acknowledgement_template = (
        "Your demonstration public-authority grievance has been recorded in the mock "
        "CPGRAMS simulator."
    )
