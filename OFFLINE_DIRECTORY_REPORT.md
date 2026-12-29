# OFFLINE_DIRECTORY_REPORT — THOR SOLUTIONS

**Status:** **VERIFIED WORKING** (Local IndexedDB + PWA caching; server-wide multi-device sync table not yet migrated.)

## Features Verified
- Dedicated route **`/directory`** linked from desktop & mobile navigation and homepage.
- **IndexedDB persistence** (`thor-solutions-directory` v1) + **PWA Service Worker** ([`sw.js`](apps/web/public/sw.js)) caching `/`, `/directory`, `/citizen/home`, `/icon.svg`.
- **8+ categories** with cascading filters for sector, district, mandal, village/ward, and live text search.
- Displays **last synchronization timestamp**, online/offline badge, office address, working hours, and verification badge.
- Auto-syncs active department verification when returning online without overwriting admin-added local entries.
- **Verified public emergency shortcodes** (`112`, `100`, `101`, `108`, `104`, `1912`, `181`, `1098`) render dialable `tel:` links with official source notes.
- **Demonstration placeholder entries** (`0000000001`–`0000000005`: Demo Municipal Helpdesk, Demo Panchayat Office, Demo Water Supply Office, Demo Electricity Office, Demo Health Department) display **`DEMO CONTACT – NOT A REAL HELPLINE`** and are strictly **non-dialable**.
- **Admin panel** (`role === "admin"`) allows adding/removing verified local contacts on the device.
