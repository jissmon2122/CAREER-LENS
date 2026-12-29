# CareerLens 2.0 — Progress Tracker

**Last updated:** 2026-12-29  
**Current commit baseline:** `a7be4db` (Phase I before Phase II edits)

## Done
- Created `AGENTS.md` in project root.
- Saved full master prompt to `docs/SPEC.md`.
- Completed read-only Phase I repository audit → `docs/AUDIT.md` (verified frontend `npm run build` passes; backend tests **not** run because `.env` targets live MongoDB Atlas).
- Added `Cross-Origin-Opener-Policy: same-origin-allow-popups` header in `frontend/vercel.json` and `frontend/vite.config.js` to address Google OAuth popup `window.closed` COOP warning.

## Pending
- Phase I Stabilisation (Prompt 2): fix CRITICAL and HIGH bugs from `docs/AUDIT.md` with regression tests (no new features).
- Phase II Plan (`docs/PLAN.md` — Prompt 3): MVP / Next / Stretch breakdown with data sources, licences, APIs, collections, owners, and testable "done when".
- Core Modules 1–7 & 10 Distinctive Features & CareerLens AI Mentor (incremental, one task at a time).
- Additional docs requested in `docs/SPEC.md`: `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `MODEL_EVALUATION.md`, `DEPLOYMENT_GUIDE.md`.

## Known Bugs (from `docs/AUDIT.md`)
- **Critical:** Missing RBAC on `/api/admin/datasets/ingest` & `/api/admin/forecast/train`; unauthenticated `/api/ai/semantic-match`.
- **High:** Permissive CORS matching (`'localhost' in origin`, any `*.vercel.app`); fail-open default secrets; missing `MAX_CONTENT_LENGTH` / magic-byte / path-traversal checks on resume upload; `job_matching.py:112` experience bug; `/api/jobs/recommended` missing `file_data_base64` when re-analyzing; unlabelled synthetic data in Salary module.
- **Medium:** Fabricated MAE/RMSE/MAPE when `n < 4` (`evaluation.py`); silent `"2026-09"` date default (`preprocessing.py`); `UserJobActionModel` crash when DB is `None`; `/match` Tamil Nadu vs `WORLDWIDE` mismatch; `admin.py` 6M vs 36M forecast schema conflict; `/skills/acquire` validation/cache/evidence gap; Google OAuth access-token audience check gap.
- **Low:** Raw `str(e)` in error responses; unvalidated `action` in `/api/jobs/action`; stale `README.md` / `DEPLOYMENT.md` / `.env.example`; unused `skills`/`user_skills`/`job_skills` models.

## Next Step
Awaiting user approval to start **Prompt 2 (Stabilise Phase I — Critical & High fixes only, with regression tests)** or **Prompt 3 (`docs/PLAN.md`)**.
