# GOVCONNECT 360 — Government Integration Gateway Architecture

GOVCONNECT 360 (`apps/api/app/govconnect/`) is a provider-neutral integration gateway supporting three explicit modes:

1. **OFFICIAL API MODE** — Activated **only** when official API documentation, approved credentials, and permissions are configured.
2. **ASSISTED PORTAL MODE** — Generates a complete complaint package and opens the verified official portal so the citizen completes login, OTP, CAPTCHA, and submission directly. Return workflow records the official registration ID marked `citizen_provided`.
3. **SANDBOX MODE** — Fully working simulator returning `SIM-PV-...` IDs always labeled **`SIMULATED DEMO — NOT SUBMITTED TO GOVERNMENT`**.

Every connector implements `GovernmentPortalConnector` (`get_capabilities`, `validate_complaint`, `prepare_submission`, `submit_complaint`, `get_submission_status`, and optional `receive_status_event`).
