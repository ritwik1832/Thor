# External Status Tracking & Webhook Security

- **Database tracking**: `external_complaint_links` stores `external_reference_id`, `submission_mode`, `submission_status`, `external_status`, `external_remarks`, `verification_status`, `is_simulated`, `submitted_at`, and `last_synced_at`.
- **Webhook verification**: `POST /api/v1/govconnect/webhooks/{provider}` validates `X-GovConnect-Signature` using constant-time HMAC-SHA256 (`hmac.compare_digest`). Unsigned webhooks or providers without a configured secret are strictly rejected with HTTP `401`.
- **Manual/Citizen-provided references**: Assisted Portal submissions store citizen-entered IDs explicitly as `verification_status = "citizen_provided"` and `submission_status = "manual_verification_required"`.
- **Sandbox events**: Explicitly tagged `is_simulated = true` and `event_source = "sandbox_event"`.
