# Data Privacy & Anonymization

`redact_pii()` removes:
- Phone numbers (`[PHONE_REDACTED]`)
- Email addresses (`[EMAIL_REDACTED]`)
- Aadhaar-like 12-digit numbers (`[ID_REDACTED]`)
- PAN-like identifiers (`[PAN_REDACTED]`)

Unapproved production citizen data must never be exported for training or committed to GitHub.
