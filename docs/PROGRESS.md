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
- **Module 1: Advanced AI Resume Intelligence (MVP)**:
  - Installed `python-docx>=1.1.0` in `backend/venv` and added to `backend/requirements.txt`.
  - Added `backend/app/services/docx_service.py` (safe ZIP/DOCX validation, zip-bomb cap, paragraph/table extraction matching `PDFService` contract).
  - Added `backend/app/services/resume_intelligence_service.py` (preserves `ExtractionService.extract_skills()` regex baseline; adds contextual taxonomy extraction, sentence-level evidence per skill, negation filtering, achievements, missing sections, weak bullet detection, and baseline vs. contextual metadata).
  - Updated `backend/app/config.py`, `backend/app/models/resume.py`, `backend/app/models/resume_analysis.py`, `backend/app/routes/resume.py` to support `.pdf` & `.docx` uploads/analysis + owner-scoped `DELETE /api/resume/<resume_id>`.
  - Updated `frontend/src/services/api.js`, `frontend/src/pages/ResumeUpload.jsx`, `frontend/src/pages/Dashboard.jsx` (`.pdf,.docx` upload, traceable skill evidence, missing sections, weak bullet feedback, delete resume button).
  - Added `backend/scripts/evaluate_resume_extraction.py` and `backend/datasets/resume_eval_format.md` (P/R/F1/time comparison; **never fabricates labels**).
  - Verified with `backend/test_module1_resume_intelligence.py` (**5/5 passed in 13.615s**, isolated from live Atlas) and `frontend` `npm run build` (`398.56 kB`, 6.31s).
- **Module 2: Multi-Career Recommendation Engine (MVP)**:
  - Added `backend/app/data/career_roles.json` (10 canonical roles with differentiator, core, preferred, and transferable skills, qualifications, and development steps).
  - Added `backend/app/models/career_recommendation.py` (`career_recommendations` collection with in-memory fallback, scoped per user).
  - Added `backend/app/services/career_recommendation_service.py` implementing & comparing `hybrid`, `skill_overlap` (role-weighted with generic-skill guard), `tfidf`, `bm25`, and `sbert` (re-normalizes cleanly when Sentence-BERT is not loaded in RAM). Returns top 5 roles with score breakdown, matched/missing/transferable skills, verbatim resume evidence, and disclaimer.
  - Added `backend/app/routes/careers.py` (`GET /api/careers/roles`, `GET /api/careers/recommendations`, `GET /api/careers/history`) registered in `backend/app/__init__.py`.
  - Added `backend/scripts/evaluate_career_recommendations.py` and `backend/datasets/career_eval_format.md` (Precision@5, Recall@5, NDCG@5, MAP@5 on human-labelled data only — **never fabricates labels**).
  - Added `frontend/src/pages/CareerRecommendationsPage.jsx` at `/dashboard/careers` and wired `careerAPI` in `api.js`, `App.jsx`, and `Navbar.jsx`.
  - Verified with `backend/test_module2_career_recommendations.py` (**4/4 passed in 9.175s**, including anti-Python-false-positive test) and `frontend` `npm run build` (`408.73 kB`, 4.17s).
- **Module 3: Adaptive AI Learning Roadmap (MVP)**:
  - Added `backend/app/data/verified_resources.json` (curated prerequisite DAG, difficulty levels, estimated hours, practical exercises, and verified official docs/provider links only — no generated URLs).
  - Added `backend/app/models/learning_progress.py` (`learning_progress` & `assessments` collections with in-memory fallback, scoped per user, separate from resume-extracted skills).
  - Added `backend/app/services/adaptive_roadmap_service.py` (Kahn's topological sort with cycle detection, dynamic recalculation on skill completion or `< 60%` assessment score, prerequisite refresher flagging, weekly & monthly scheduling from `hours_per_week`).
  - Added `backend/app/routes/adaptive_roadmap.py` (`GET /api/roadmap/adaptive/<role_id>`, `POST /api/roadmap/progress`, `POST /api/roadmap/assessment`) registered in `backend/app/__init__.py`.
  - Added `frontend/src/pages/AdaptiveRoadmapPage.jsx` at `/dashboard/adaptive-roadmap/:roleId?`, wired `adaptiveRoadmapAPI` in `api.js`, `App.jsx`, and linked from each role card in `CareerRecommendationsPage.jsx`.
  - Verified with `backend/test_module3_adaptive_roadmap.py` (**3/3 passed in 0.825s**) and `frontend` `npm run build` (`418.64 kB`, 4.81s).

## Pending
- **Phase I Medium/Low cleanups** (optional before or alongside Phase II): fix `evaluation.py` fake `n<4` metrics, `preprocessing.py` silent `"2026-09"` date fallback, `UserJobActionModel` offline crash, `/match` Tamil Nadu vs `WORLDWIDE` mismatch, `admin.py` 6M vs 36M forecast schema conflict, `/skills/acquire` validation/cache/evidence separation, Google OAuth access-token audience check, raw `str(e)` error responses, `POST /api/jobs/action` enum validation, doc drift (`README.md`, `DEPLOYMENT.md`, `.env.example`), unused models (`skills`, `user_skills`, `job_skills`).
- **Module 4: Advanced Skill-Demand Forecasting** (dataset audit first → stop for approval → chronological backtesting, MAE/RMSE/MASE/sMAPE).
- **Tier 3 & 4:** Mock Interview, Salary Intelligence (needs real dataset), Explainable Career Advisor, Career Twin, What-If Simulator, Skill Proof, Placement Drive Intelligence, Application Analyzer, Daily Missions, Skill Drift, Communication Coach, Peer Benchmarking (cohort ≥ 10), Opportunity Agent, CareerLens AI Mentor.
- Remaining docs from `docs/SPEC.md`: `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `MODEL_EVALUATION.md`, `DEPLOYMENT_GUIDE.md`.

## Known Blockers
- Hand-labelled resume dataset (`backend/datasets/eval/resume_skills_labelled.jsonl` — format in `backend/datasets/resume_eval_format.md`) needed to run Module 1 P/R/F1 eval; human-labelled resume→role dataset (Module 2 P@5/R@5/NDCG@5/MAP@5); real labelled salary dataset (Module 6).
- `JOOBLE_API_KEY`, `INDIANAPI_API_KEY`, and any LLM API key not configured locally.

## Next Step
Start **Module 4: Advanced Skill-Demand Forecasting** — **Step 1 (read-only dataset audit)**: inspect the real date range, gaps, and monthly point counts per skill and city, then stop for approval before editing forecasting models.
