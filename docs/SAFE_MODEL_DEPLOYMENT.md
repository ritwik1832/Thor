# Safe Model Deployment & Rollback

Lifecycle states: `BASELINE` → `EXPERIMENTAL` → `EVALUATED` → `APPROVED` → `ACTIVE` → (`REJECTED` / `ROLLED_BACK`).
- Activation requires prior administrator `APPROVED` state.
- `ModelRegistry.activate()` records the previous active model per `component_type` so `POST /api/v1/model-lab/models/rollback` restores it immediately.
- Every approve, activate, and rollback action appends an immutable audit record (`DeploymentAuditEntry`).
