# CareerLens 2.0 — Progress Tracker

**Last updated:** 2026-12-29  
**Previous baseline commit:** `0e075c7`

## Done
- Created `AGENTS.md`, `docs/SPEC.md`, `docs/AUDIT.md`, `docs/PROGRESS.md`.
- Added `Cross-Origin-Opener-Policy: same-origin-allow-popups` in `frontend/vercel.json` and `frontend/vite.config.js` (`0e075c7`).
- Created `docs/PLAN.md` (MVP / Next / Stretch breakdown with dependencies, data sources/licences, APIs, collections, owners, blockers, and testable "done when").
- **Phase I Stabilisation — fixed all 8 Critical & High bugs from `docs/AUDIT.md`** (with zero new features and isolated regression tests):
  1. **RBAC on `/api/admin/*`** (`user.py`, `auth.py`, `admin.py`): added `role` field (always `"student"` on public signup), `admin_required` decorator, and applied it to `POST /api/admin/datasets/ingest` & `POST /api/admin/forecast/train`. Also fixed latent `google_id` `NameError` in `UserModel.update_profile()` in-memory fallback.
  2. **Auth + payload limits on `POST /api/ai/semantic-match`** (`ai.py`): requires `@jwt_required`, validates types, caps text at 10,000 chars and skill lists at 100 items.
  3. **Strict CORS origin matching** (`app/__init__.py`): replaced substring `'localhost' in origin` and wildcard `*.vercel.app` with exact allowlist + strict localhost regex.
  4. **Fail-closed production secrets** (`config.py`, `app/__init__.py`): refuses to start in production (`FLASK_ENV=production` or `RENDER=true`) with default placeholder `SECRET_KEY` / `JWT_SECRET_KEY`.
  5. **Resume upload hardening** (`config.py`, `routes/resume.py`): added Flask `MAX_CONTENT_LENGTH`, `%PDF-` magic-byte header validation, empty-file rejection, `uuid4` stored filenames, and `os.path.realpath` path-traversal guard.
  6. **Experience scoring bug** (`services/job_matching.py`): fixed line 112 so students/freshers no longer receive 100% experience match on 2–5 yr / 5+ yr roles (now 25% on senior roles, 60% on mid roles).
  7. **Ephemeral disk resume reconstruction bug** (`routes/job.py`): `/api/jobs/recommended` now fetches full resume document (with `file_data_base64`) before calling `execute_resume_analysis_pipeline()`.
  8. **Synthetic salary honesty label** (`services/salary/model_engine.py`, `frontend/src/pages/SalaryPredictionPage.jsx`): added `is_synthetic_data: true`, `data_source_type: "synthetic_benchmark"`, honest `data_freshness`, `data_source_disclaimer`, and a visible UI notice banner.
- Added isolated regression test suite `backend/test_phase1_stabilisation.py` (**12/12 passed in 3.809s**, zero writes to live MongoDB Atlas).
- Verified `frontend` production build (`cmd /c "npm run build"` → exit 0, 110 modules, `394.45 kB`, 3.17s).

## Pending
- **Phase I Medium/Low cleanups** (optional before or alongside Phase II): fix `evaluation.py` fake `n<4` metrics, `preprocessing.py` silent `"2026-09"` date fallback, `UserJobActionModel` offline crash, `/match` Tamil Nadu vs `WORLDWIDE` mismatch, `admin.py` 6M vs 36M forecast schema conflict, `/skills/acquire` validation/cache/evidence separation, Google OAuth access-token audience check, raw `str(e)` error responses, `POST /api/jobs/action` enum validation, doc drift (`README.md`, `DEPLOYMENT.md`, `.env.example`), unused models (`skills`, `user_skills`, `job_skills`).
- **Module 1: Advanced AI Resume Intelligence** (awaiting approval to install `python-docx` for DOCX upload + user-provided hand-labelled test set for P/R/F1).
- **Module 2: Multi-Career Recommendation Engine** (top 5 roles, TF-IDF / BM25 / skill overlap / SBERT / hybrid comparison + anti-Python-false-positive test).
- **Module 3: Adaptive AI Learning Roadmap** (prerequisite DAG, topological sort, curated verified resource JSON).
- **Module 4: Advanced Skill-Demand Forecasting** (dataset audit first → stop for approval → chronological backtesting, MAE/RMSE/MASE/sMAPE).
- **Tier 3 & 4:** Mock Interview, Salary Intelligence (needs real dataset), Explainable Career Advisor, Career Twin, What-If Simulator, Skill Proof, Placement Drive Intelligence, Application Analyzer, Daily Missions, Skill Drift, Communication Coach, Peer Benchmarking (cohort ≥ 10), Opportunity Agent, CareerLens AI Mentor.
- Remaining docs from `docs/SPEC.md`: `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `MODEL_EVALUATION.md`, `DEPLOYMENT_GUIDE.md`.

## Known Blockers
- Hand-labelled resume dataset (Module 1 eval), human-labelled resume→role dataset (Module 2 P@5/R@5/NDCG@5/MAP@5), real labelled salary dataset (Module 6).
- `JOOBLE_API_KEY`, `INDIANAPI_API_KEY`, and any LLM API key not configured locally.
- Approval needed before installing `python-docx` for Module 1 DOCX upload.

## Next Step
Start **Phase II MVP — Module 1 (Resume Intelligence)** and **Module 2 (Multi-Career Recommendation Engine)** (plus confirm whether `python-docx` may be installed for DOCX support, and supply/confirm labelled test-set format if you want P/R/F1 evaluated).
