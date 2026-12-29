# GOVERNMENT_INTEGRATION_STATUS — THOR SOLUTIONS

## Portal Readiness Matrix

| Portal / Channel | Integration Mode | Status | Official API Access |
| --- | --- | --- | --- |
| **Puramithra** (`emunicipal.ap.gov.in`) | `assisted_portal` / `mock_puramithra` | **BLOCKED BY EXTERNAL ACCESS** / **MOCK / SIMULATED** | No authorized API credentials or spec. |
| **MeeKosam / PGRS** (`meekosam.ap.gov.in`) | `assisted_portal` / `mock_meekosam` | **BLOCKED BY EXTERNAL ACCESS** / **MOCK / SIMULATED** | No authorized API credentials or spec. |
| **CPGRAMS** (`pgportal.gov.in`) | `assisted_portal` / `mock_cpgrams` | **BLOCKED BY EXTERNAL ACCESS** / **MOCK / SIMULATED** | No authorized API credentials or spec. |
| **Health Department Channel** | `official_api` / `mock_health` | **BLOCKED BY EXTERNAL ACCESS** / **MOCK / SIMULATED** | `api_key_pending` (`not_configured`). |
| **GOVCONNECT Sandbox Simulator** | `sandbox` | **MOCK / SIMULATED** | Local demo only (`SIM-PV-...` refs). |

## Safety Guarantees
- Never scrapes protected government portals or bypasses CAPTCHA/authentication.
- Never presents simulated/mock references as official government submissions.
- Citizen confirmation is strictly enforced before any external submission attempt.
- Demo records are separated via `is_simulated` across database tables.

## Requirements to Activate Official Live Submission
1. Formal MoU / written API authorization from the relevant government authority.
2. Official API documentation, sandbox & production credentials, webhook signing secret, and IP allowlisting.
3. Official department & category taxonomy verification (replacing `provisional` mappings in `service_catalog`).
4. Backend-only secret storage (never `NEXT_PUBLIC_*`) and sign-off testing before setting `GOVCONNECT_MODE=official_api`.
