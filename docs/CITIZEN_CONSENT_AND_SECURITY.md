# Citizen Consent & Government Integration Security

1. **Explicit Consent Gate**: `SubmissionDispatcher` refuses to execute any submission unless the owning citizen has granted timestamped consent (`consent_given = true`, `consent_at IS NOT NULL`).
2. **Idempotency**: Deterministic SHA-256 idempotency keys (`gc-<provider>-<hash>`) prevent duplicate submissions across retries.
3. **Timeouts & Circuit Breaker**: 15s request timeout and automatic circuit breaker opening after 3 consecutive provider failures.
4. **No Stored Secrets**: API keys live exclusively in backend environment variables — never in PostgreSQL tables, frontend code, or Git.
5. **No Stored Portal Passwords**: Assisted mode lets citizens authenticate directly on official government websites.
6. **Database RLS**: Migration `20261229000700_govconnect_tables.sql` enables RLS on all 5 new tables so citizens access only their own consents/links and officers access only authorized complaints.
