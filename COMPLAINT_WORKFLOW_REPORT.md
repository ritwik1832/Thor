# COMPLAINT_WORKFLOW_REPORT — THOR SOLUTIONS

**Status:** **VERIFIED WORKING**

## Complete Connected Workflow
1. Citizen signs in via `/citizen/login` (Supabase Auth).
2. Citizen speaks in Telugu, English, or mixed Telugu-English (or types text).
3. Sarvam Saaras v4 streams real-time partial and final transcripts via `/api/v1/voice/stream`.
4. `POST /api/v1/voice/analyze` runs **Gemini (`gemini-3.5-flash-lite`) + Agent 2 (Issue Understanding) + Agent 3 (Jurisdiction & Division Routing)** to prepare a structured draft **without auto-submitting**.
5. **Mandatory Confirmation Screen** displays title, description, detected location, category, severity, department, and division with three buttons:
   - `CONFIRM AND REGISTER COMPLAINT`
   - `EDIT COMPLAINT`
   - `CANCEL`
   Plus verbal confirmations: `"Yes, register my complaint."` / `"అవును, ఫిర్యాదు నమోదు చేయండి."` / `"No, edit it."` / `"వద్దు, మార్చండి."`.
6. Confirmation calls the **real** `POST /api/v1/complaints` endpoint with double-submit lock (`submittingComplaintRef`).
7. Supabase persists `public.complaints`, `public.complaint_issues`, and `public.complaint_history` and returns the real generated `reference_code` (`PV-2026-...`).
8. Failures preserve the draft honestly with the exact error reason — never displaying fake success.

## Live Persistence Verification
- Created temporary complaint **`PV-2026-64A2CCBD`** (`HTTP 201`, EN+TE descriptions, 2 issues, coordinates, `citizen_id` verified).
- Verified retrieval after logout & fresh login (`HTTP 200`), admin read (`HTTP 200`), and clean deletion afterward (`HTTP 204`).
