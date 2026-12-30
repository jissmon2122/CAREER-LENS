# CareerLens 2.0 — Progress Tracker

**Last updated:** 2026-12-30  
**Target branch:** `main` (`https://github.com/jissmon2122/CAREER-LENS.git`)

## Done
- **Foundation & Governance (`f4d1d5e`, `0e075c7`):**
  - `AGENTS.md`, `docs/SPEC.md`, `docs/AUDIT.md`, `docs/PLAN.md`.
  - Fixed Google OAuth popup COOP header in `frontend/vercel.json` and `frontend/vite.config.js`.
- **Phase I Stabilisation (`f5070b2`):**
  - Fixed all 8 Critical & High bugs from `docs/AUDIT.md` (admin RBAC, AI endpoint auth + caps, strict CORS, fail-closed production secrets, PDF upload hardening, experience match scoring, ephemeral disk resume reconstruction, synthetic salary honesty disclaimer).
  - Additional cleanup (2026-12-30): guarded `UserJobActionModel.get_collection()` against offline `None` DB; updated `backend/.env.example` with Render 512 MB AI/thread vars and optional LLM keys.
- **Module 1: Advanced AI Resume Intelligence (`cea0601`):**
  - PDF + DOCX (`python-docx`), hybrid baseline + contextual extraction with sentence-level evidence, owner-scoped delete API, eval harness (`backend/scripts/evaluate_resume_extraction.py`).
- **Module 2: Multi-Career Recommendation Engine (`e608d3f`):**
  - 10 canonical roles, 5 rankers (`hybrid`, role-weighted `skill_overlap`, `tfidf`, `bm25`, `sbert`), anti-Python-false-positive check, eval harness (`backend/scripts/evaluate_career_recommendations.py`), `/dashboard/careers`.
- **Module 3: Adaptive AI Learning Roadmap (`48eda05`):**
  - Curated prerequisite DAG + verified HTTPS URLs (`verified_resources.json`), Kahn's topological sort + cycle check, dynamic revision flags (`< 60%`), weekly/monthly plans, `/dashboard/adaptive-roadmap/:roleId?`.
- **Module 4: Advanced Skill-Demand Forecasting (`ac837bc`):**
  - Read-only live Atlas audit saved in `docs/FORECAST_DATASET_AUDIT.md` (`5,701` jobs, severe `2026-09` skew of 45.9%).
  - Removed hardcoded `"2026-09"` date fallback and fake `n < 6` metrics; added MASE & sMAPE; added `GET /api/forecasting/audit-dataset` and `GET /api/forecasting/locations`; explicitly skipped Holt-Winters / LSTM / GRU.
- **Modules 5 & 7, Features 1–10 & CareerLens AI Mentor (Backend + Frontend):**
  - Registered `interview_bp`, `career_twin_bp`, `placement_bp`, and `career_ops_bp` in `backend/app/__init__.py`.
  - Owner-scoped MongoDB models (with isolated in-memory fallback) in `backend/app/models/phase2_collections.py`.
  - Honest fallback notices updated in `mock_interview_service.py` and `career_ops_service.py` (never claims live LLM ran when using deterministic logic).
  - Created 5 responsive React pages with loading, error, and empty states:
    - `MockInterviewPage.jsx` (`/dashboard/mock-interview`) — includes Communication Coach (Feature 8).
    - `EmployabilityPage.jsx` (`/dashboard/employability`) — Readiness Summary, Career Twin (consent/edit/delete), What-If Simulator (non-mutating), Skill Proof Matrix (`externally_verified: false`).
    - `PlacementPage.jsx` (`/dashboard/placement`) — conservative `Met` / `Not met` / `Could not determine` eligibility checker.
    - `CareerHubPage.jsx` (`/dashboard/career-hub`) — Daily Missions (adaptive difficulty + streak), Application Analyzer (CRUD, no guessed rejection reason), Skill Drift (`INSUFFICIENT_DATA` guard), Peer Benchmarking (strictly hides cohorts `< 10`), Opportunity Agent (source/date, no auto-apply).
    - `MentorChatPage.jsx` (`/dashboard/mentor`) — profile-grounded chat, labelled fallback, mutation confirmation guard, saved history.
  - Added quick navigation links in `Dashboard.jsx` and `Navbar.jsx`, and full API wrappers in `frontend/src/services/api.js`.
- **Documentation Suite Completed:**
  - `docs/ARCHITECTURE.md`
  - `docs/DATABASE_DESIGN.md`
  - `docs/API_DOCUMENTATION.md`
  - `docs/MODEL_EVALUATION.md`
  - `docs/DEPLOYMENT_GUIDE.md`
  - `docs/FORECAST_DATASET_AUDIT.md`

## Verified Test Results (2026-12-30, isolated — zero writes to live Atlas)
- `backend/test_phase1_stabilisation.py`: **12/12 passed** (5.081s)
- `backend/test_module1_resume_intelligence.py`: **5/5 passed** (9.878s)
- `backend/test_module2_career_recommendations.py`: **4/4 passed** (8.661s)
- `backend/test_module3_adaptive_roadmap.py`: **3/3 passed** (0.975s)
- `backend/test_module4_forecasting.py`: **3/3 passed** (0.001s)
- `backend/test_phase2_suite.py`: **4/4 passed** (1.911s)
- `frontend` `cmd /c "npm run build"`: **passed** (`dist/assets/index-BhVaFKk4.js 465.16 kB`, 4.39s)

## Known Blockers & External Dependencies
- **Human-labelled evaluation datasets do not exist yet:**
  - Module 1 P/R/F1 needs `backend/datasets/eval/resume_skills_labelled.jsonl`.
  - Module 2 P@5/R@5/NDCG@5/MAP@5 needs `backend/datasets/eval/career_recommendations_labelled.jsonl`.
  - Module 6 validated salary model needs genuine labelled salary data (current model stays explicitly labelled `is_synthetic_data: True`).
- **Missing API keys in local `backend/.env`:** `JOOBLE_API_KEY`, `INDIANAPI_API_KEY`, and LLM API keys (`OPENAI_API_KEY` / `GEMINI_API_KEY` / `LLM_API_KEY`).
- **Forecasting dataset quality:** ingestion bursts in `2026-09` (45.9% of jobs) prevent reliable seasonal/deep time-series forecasting until balanced historical snapshots accumulate.
- **Not yet run:** live MongoDB Atlas write tests, live browser E2E click-through against the deployed Render/Vercel stack, and live LLM provider generation.

## Remaining Low-Priority Backlog
- Align `/api/jobs/<id>/match` geographic filter with `WORLDWIDE` on `/recommended`.
- Add enum validation on `POST /api/jobs/action`.
- Separate `/api/skills/acquire` self-declared skills from resume `technical_skills` and clear `_RECOMMENDATIONS_CACHE`.
- Verify token audience on Google OAuth access-token fallback branch.
