# CareerLens 2.0 — Phase I Repository Audit

**Date:** 2026-12-29  
**Repository:** `career-intelligence-platform` (branch `main`, commit `a7be4db`)  
**Mode:** Read-only audit — **no source code edited, no packages installed, no database data or schema modified**.  
**Inputs read:** `AGENTS.md`, `docs/SPEC.md`, existing source files across `backend/`, `frontend/`, `docs/`, and deployment configs.

---

## Verification Boundary (Honesty Notice)

| Method | What was checked |
| :--- | :--- |
| **Verified by running** | `git status` / `git log` / `git ls-files`; `frontend` production build (`cmd /c "npm run build"` → exit 0, 110 modules, `index-O12d6XvG.js 393.84 kB`, 2.83s); safe key-presence check on `backend/.env` (values redacted); row count of `backend/datasets/raw/sample_jobs.csv` (31 lines = header + 30 records). |
| **Inferred by reading code** | All backend API behavior, MongoDB schemas/collections, ML/scoring/forecasting/salary logic, security issues, and frontend integration details listed below. |
| **Not run (and why)** | Backend `test_*.py` suites and live Flask/Vite dev servers were **not** run in this audit because `backend/.env` points to live MongoDB Atlas (`career_intelligence`), and `AGENTS.md` forbids changing database data or running destructive tests against production data without approval. |

---

## 1. Folder Structure, Run Commands & Environment Variables

### 1.1 Folder Structure (tracked files, excluding `node_modules`/`venv`/`__pycache__`)
- **Root:** `AGENTS.md`, `README.md`, `DEPLOYMENT.md`, `Dockerfile`, `docker-compose.yml`, `render.yaml`, `CareerLens_Salary_Ablation_Study_Report.pdf`, `generate_ablation_pdf.py`, `.gitignore`
- **`docs/`:** `SPEC.md` (added), `AUDIT.md` (this file), `api-documentation.md`, `database-schema.md`, `dataset-documentation.md`, `google-oauth-setup.md`
- **`backend/`:**
  - Entrypoints/deploy: `run.py`, `wsgi.py`, `requirements.txt`, `Dockerfile`, `Procfile`, `.env.example`
  - `app/__init__.py`, `app/config.py`, `app/db.py`, `app/utils/validators.py`, `app/data/skills.json`
  - `app/routes/` (9 blueprints): `auth.py`, `user.py`, `resume.py`, `job.py`, `skill_gap.py`, `forecasting.py`, `salary.py`, `ai.py`, `admin.py`
  - `app/models/` (11 files): `user.py`, `resume.py`, `resume_analysis.py`, `job.py`, `job_match.py`, `skill.py`, `skill_gap_analysis.py`, `learning_roadmap.py`, `skill_forecast.py`, `dataset_metadata.py`, `user_job_action.py`
  - `app/ai/`: `embedding_service.py`, `semantic_matcher.py`
  - `app/services/`: `pdf_service.py`, `file_service.py`, `resume_validator.py`, `extraction_service.py`, `scoring_service.py`, `role_inference_service.py`, `role_relevance_service.py`, `role_taxonomy.py`, `seniority_service.py`, `location_tier_service.py`, `geo_eligibility_service.py`, `eligibility_service.py`, `job_service.py`, `job_cleaner.py`, `job_matching.py`, `deduplication.py`, `match_simulator.py`, `skill_gap.py`, `learning_roadmap.py`
  - `app/services/forecasting/`: `preprocessing.py`, `skill_taxonomy.py`, `skill_registry.py`, `skill_frequency.py`, `forecasting_models.py`, `evaluation.py`, `trend_analysis.py`, `recommendations.py`
  - `app/services/job_providers/`: `provider_factory.py`, `base_provider.py`, `adzuna_provider.py`, `jooble_provider.py`, `indian_api_provider.py`, `remotive_provider.py`, `arbeitnow_provider.py`, `mock_live_provider.py` (disabled)
  - `app/services/salary/`: `benchmarks.py`, `model_engine.py`, `salary_service.py`
  - `datasets/`: `README.md`, `raw/sample_jobs.csv` (30 synthetic records), `processed/.gitkeep`
  - `uploads/resumes/.gitkeep`
  - Tests/scripts: 18 `test_*.py` files + `e2e_live_test.py`, `live_smoke_test.py`, `verify_domains.py`
- **`frontend/`:**
  - Config/deploy: `package.json`, `vite.config.js`, `vercel.json`, `Dockerfile`, `.env.example`, `index.html`
  - `src/`: `main.jsx`, `App.jsx`, `index.css`
  - `src/context/`: `AuthContext.jsx`, `JobContext.jsx`
  - `src/services/`: `api.js`, `authService.js`
  - `src/components/`: `Navbar`, `Footer`, `ProtectedRoute`, `LoadingSpinner`, `GoogleAuthButton`, `RecommendedJobs`, `LiveJobCard`, `JobMatchModal`
  - `src/pages/` (10): `Home`, `Login`, `Register`, `Dashboard`, `ResumeUpload`, `LiveJobSearchPage`, `SkillGapPage`, `LearningRoadmapPage`, `SkillDemandPage`, `SalaryPredictionPage`

### 1.2 How to Run
```powershell
# Backend (from backend/)
.\venv\Scripts\activate
python run.py

# Frontend (from frontend/)
npm install
npm run dev

# Frontend production build (from frontend/)
cmd /c "npm run build"
```

### 1.3 Environment Variables

| Location | Variable | Status in local `.env` / `.env.example` |
| :--- | :--- | :--- |
| Backend | `FLASK_ENV`, `DATABASE_NAME`, `UPLOAD_FOLDER`, `MAX_FILE_SIZE` | Set (`FLASK_ENV=development`, `career_intelligence`) |
| Backend | `SECRET_KEY`, `JWT_SECRET_KEY`, `GOOGLE_CLIENT_ID` | Set in `.env` (dangerous defaults exist in `app/config.py`) |
| Backend | `MONGO_URI` | Set in `.env` (`mongodb+srv://...` Atlas cluster) |
| Backend | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Set in `.env` |
| Backend | `JOOBLE_API_KEY`, `INDIANAPI_API_KEY` | **Missing/placeholder** in `.env` despite `ENABLED=true` |
| Backend | `FRONTEND_URL`, `CORS_ORIGINS`, `JWT_EXPIRATION_HOURS`, `LIVE_JOB_CACHE_TTL`, `LIVE_JOB_MAX_AGE_DAYS`, `ADZUNA_*`, `JOOBLE_*`, `INDIANAPI_*` | Listed in `backend/.env.example` |
| Backend (undocumented in `.env.example`) | `AI_ENABLED`, `AI_MODEL_NAME`, `AI_SEMANTIC_WEIGHT`, `EXISTING_MATCH_WEIGHT`, `GOOGLE_CLIENT_SECRET`, `PORT`, `OMP_NUM_THREADS`, `TOKENIZERS_PARALLELISM` | Read by `app/config.py` / Docker / Render, missing from `backend/.env.example` |
| Frontend | `VITE_API_BASE_URL`, `VITE_GOOGLE_CLIENT_ID` | Listed in `frontend/.env.example` |

*Doc drift:* `DEPLOYMENT.md` still instructs installing `spaCy` (`en_core_web_sm`), though `spacy` was removed from `backend/requirements.txt`, `Dockerfile`, and `backend/Dockerfile`.

---

## 2. Feature & API Audit Table

Status legend: **Working** | **Partial** | **Broken** | **Missing** | **Security issue**  
*(All backend entries are "inferred by reading code" unless marked "verified by running".)*

| Module / Endpoint | Method & Auth | Status | File Path | Notes / How Checked |
| :--- | :--- | :--- | :--- | :--- |
| Health / Liveness / Readiness (`/`, `/health`, `/api/health`, `/health/live`, `/api/health/live`, `/health/ready`, `/api/health/ready`) | GET, Public | Working | `backend/app/__init__.py` | Read code. Checks `Database.is_connected()` and `embedding_service.is_available()`. |
| Register (`/api/auth/register`) | POST, Public | Working | `backend/app/routes/auth.py` | Read code. Validates fields/email/password ≥6 chars, hashes via Werkzeug, returns 409 on dup. |
| Login (`/api/auth/login`) | POST, Public | Working | `backend/app/routes/auth.py` | Read code. Checks password hash, issues HS256 JWT. |
| Google OAuth (`/api/auth/google`) | POST, Public | **Partial / Security issue** | `backend/app/routes/auth.py` | Read code. Verifies ID token audience/issuer; however access-token path calls `userinfo` without verifying token audience/client_id, and returns raw `str(e)` on errors. |
| Current user (`/api/auth/me`) | GET, Bearer | Working | `backend/app/routes/auth.py` | Read code. Uses 30s bounded in-memory `_AUTH_USER_CACHE` (max 200). Note: cache is per-process and invalidated on profile update. |
| User profile (`/api/user/profile`) | GET/PUT, Bearer | Working | `backend/app/routes/user.py` | Read code. Updates profile and invalidates `_AUTH_USER_CACHE`. No account deletion endpoint. |
| Resume upload (`/api/resume/upload`) | POST, Bearer | **Partial / Security issue** | `backend/app/routes/resume.py` | Read code. Only checks `.pdf` extension (no `%PDF-` magic bytes, no DOCX support). Reads entire stream into RAM before checking `MAX_FILE_SIZE`; Flask `MAX_CONTENT_LENGTH` not set. Stores PDF both on disk and base64 in MongoDB. |
| List resumes (`/api/resume/my-resumes`) | GET, Bearer | Working | `backend/app/routes/resume.py` | Read code. Scoped to user; omits `file_data_base64` via projection. |
| Analyze resume (`/api/resume/analyze/<id>`) | POST, Bearer | **Partial** | `backend/app/routes/resume.py` | Read code. Scoped to user. Runs PyMuPDF (≤10 pages) → pdfplumber → RapidOCR (150 DPI, ≤3 pages). Uses `ResumeValidator` hard gate and deterministic extraction/scoring. Missing canonical path check on `file_path` and no resume deletion endpoint. |
| Get analysis (`/api/resume/analysis/<id>`) | GET, Bearer | Working | `backend/app/routes/resume.py` | Read code. Scoped to `user_id`. |
| All jobs (`/api/jobs/all`) | GET, Public | **Partial** | `backend/app/routes/job.py` | Read code. Falls back to synthetic `sample_jobs.csv` (30 rows) if DB has <5 jobs without labelling them synthetic in response. |
| Recommended jobs (`/api/jobs/recommended`) | GET, Bearer | **Broken (edge case) / Partial** | `backend/app/routes/job.py` | Read code. **Bug:** calls `execute_resume_analysis_pipeline(r_doc, user_id)` using `r_doc` fetched via `find_by_user()` which projects out `file_data_base64` — so PDF reconstruction fails on ephemeral Render disks if local file is gone. Uses `WORLDWIDE` geo policy. |
| Job match (`/api/jobs/<job_id>/match`) | GET, Bearer | **Partial / Bug** | `backend/app/routes/job.py` | Read code. Still enforces hardcoded **Tamil Nadu / `target_country="IN"`** gate while `/recommended` uses `WORLDWIDE`. Returns 404 for ephemeral live job IDs not in DB/CSV. |
| Job search (`/api/jobs/search`) | GET, Public | Partial | `backend/app/routes/job.py` | Read code. Multi-source live query + DB fallback. Unauthenticated. `JOOBLE_API_KEY` and `INDIANAPI_API_KEY` missing locally. |
| Job action (`/api/jobs/action`) | POST, Bearer | **Broken (offline) / Partial** | `backend/app/routes/job.py`, `app/models/user_job_action.py` | Read code. Does not validate `action` against allowlist. `UserJobActionModel.get_collection()` raises `TypeError` when DB is offline (`None[...]`). |
| Saved jobs (`/api/jobs/saved`) | GET, Bearer | **Broken (offline)** | `backend/app/routes/job.py`, `app/models/user_job_action.py` | Read code. Same `None[COLLECTION_NAME]` crash if DB offline. |
| Simulate match (`/api/jobs/simulate-match`) | POST, Bearer | Partial | `backend/app/routes/job.py` | Read code. Works for single job + skills list. Only for DB/CSV jobs. |
| Skill gap (`/api/skills/gap/<job_id>`) | GET, Bearer | Partial | `backend/app/routes/skill_gap.py` | Read code. Validated resume guard works; returns 404 for ephemeral live job IDs. |
| Learning roadmap (`/api/skills/roadmap/<job_id>`) | GET, Bearer | Partial | `backend/app/routes/skill_gap.py`, `app/services/learning_roadmap.py` | Read code. Uses hardcoded `RESOURCE_MAP`, not prerequisite graph / topological sort. Line 111 falls back to hardcoded `current_score = 75` if `match_analysis` is falsy. |
| Acquire skill (`/api/skills/acquire`) | POST, Bearer | **Partial / Integrity issue** | `backend/app/routes/skill_gap.py` | Read code. Appends self-declared `skill_name` directly into resume-extracted `technical_skills` without type validation, evidence distinction, or clearing `_RECOMMENDATIONS_CACHE`. |
| Forecasting categories / top-skills / skill / compare / recommendations | GET, Public except `/recommendations` (Bearer) | **Partial** | `backend/app/routes/forecasting.py` | Read code. Strict `SkillRegistry` validation on search/compare. See §4 for hardcoded metrics/date clipping flags. |
| Salary roles / locations / predict / market / autofill | GET/POST (`autofill` Bearer) | **Partial / Honesty issue** | `backend/app/routes/salary.py`, `app/services/salary/model_engine.py` | Read code. Trains `RandomForestRegressor` on **synthetic generated data** without labelling it synthetic in UI/API. No input bounds validation on `experience_years`; leaks `str(e)` on 500. |
| AI status (`/api/ai/status`) | GET, Public | Working | `backend/app/routes/ai.py` | Read code. Returns availability, model name, CPU device. |
| AI semantic match (`/api/ai/semantic-match`) | POST, **Public (no auth!)** | **Security issue** | `backend/app/routes/ai.py` | Read code. Completely unauthenticated endpoint invoking MiniLM on arbitrary request bodies. |
| Admin system-health (`/api/admin/system-health`) | GET, Public | Partial | `backend/app/routes/admin.py` | Read code. Exposes job count and DB connection state publicly. |
| Admin ingest (`/api/admin/datasets/ingest`) | POST, **Bearer (no admin role!)** | **Security issue / Partial** | `backend/app/routes/admin.py` | Read code. Any authenticated student can invoke it. Logs `sample_jobs.csv` as source regardless of whether jobs came from MongoDB. |
| Admin forecast train (`/api/admin/forecast/train`) | POST, **Bearer (no admin role!)** | **Security issue / Bug** | `backend/app/routes/admin.py` | Read code. Any authenticated student can invoke it. Uses `horizon=3` but saves `"horizon": "6M"`, conflicting with the 36M schema in `forecasting.py`. |
| Frontend pages (10 existing) | React 18 / Vite | Built cleanly (verified) | `frontend/src/App.jsx`, `src/pages/*` | Verified `npm run build` succeeds. Runtime UI behavior not exercised in browser during this audit. |
| **Phase II modules (Missing)** | — | **Missing** | — | DOCX upload, contextual NLP w/ evidence, multi-career recommendation (5 roles + TF-IDF/BM25/hybrid), prerequisite-graph adaptive roadmap, Mock Interview, Career Twin, What-If Simulator, Skill Proof, Placement Drive Intelligence, Application Analyzer, Daily Missions, Skill Drift, Communication Coach, Peer Benchmarking, Opportunity Agent, CareerLens AI Mentor (RAG/chat), Profile/Data Deletion UI. |

---

## 3. MongoDB Collections & Fields (as actually used in code)

| Collection | Model File | Key Fields Written | Notes |
| :--- | :--- | :--- | :--- |
| `users` | `app/models/user.py` | `_id`, `name`, `email`, `password_hash`, `auth_provider`, `google_id`, `profile_picture`, `education`, `degree`, `preferred_job_role`, `preferred_location`, `experience_level`, `created_at`, `updated_at` | No `role` field for RBAC/admin! Unique index on `email`. |
| `resumes` | `app/models/resume.py` | `_id`, `user_id`, `original_filename`, `stored_filename`, `file_path`, `file_type`, `file_size`, `file_data_base64`, `uploaded_at`, `status` | Index on `(user_id, is_active)` in `db.py`, though `is_active` is never written! Stores full base64 PDF blob in MongoDB. |
| `resume_analysis` | `app/models/resume_analysis.py` | `_id`, `resume_id`, `user_id`, `raw_text`, `validation_status`, `document_type`, `confidence`, `positive_signals`, `negative_signals`, `validation_reason`, `contact_information`, `education`, `technical_skills`, `categorized_technical_skills`, `soft_skills`, `projects`, `certifications`, `internships`, `work_experience`, `sections_detected`, `resume_score`, `ats_score`, `career_readiness_score`, `score_breakdown`, `ats_score_breakdown`, `strengths`, `improvements`, `analysis_status`, `created_at`, `updated_at` | Unique index on `resume_id`, index on `user_id`. Stores full `raw_text` indefinitely. `/skills/acquire` mutates `technical_skills` in place. |
| `jobs` | `app/models/job.py`, `deduplication.py` | `title`, `company`, `location`, `description`, `salary_min`, `salary_max`, `experience_required`, `industry`, `source`, `posted_date`, `created_at` (plus provider/dedup fields like `job_id`, `required_skills`, `preferred_skills`, `posted_at`, `clean_description`) | Index on `posted_at`, `title`. |
| `job_skills` | `app/models/job.py` | `job_id`, `skill_id`, `importance` | **Unused** — `JobSkillModel` is never called anywhere. |
| `skills` | `app/models/skill.py` | `name`, `category`, `description`, `created_at` | **Unused** — `SkillModel` is never called anywhere. |
| `user_skills` | `app/models/skill.py` | `user_id`, `skill_id`, `source`, `proficiency`, `created_at` | **Unused** — `UserSkillModel` is never called anywhere. |
| `job_matches` | `app/models/job_match.py` | `user_id`, `resume_id`, `job_id`, `match_score`, `match_category`, `matched_skills`, `missing_required_skills`, `missing_preferred_skills`, `breakdown`, `explainable_reasons`, `algorithm_version`, `created_at` | Upsert by `(user_id, resume_id, job_id)`. |
| `skill_gaps` | `app/models/skill_gap_analysis.py` | `user_id`, `job_id`, `required_coverage_percent`, `skill_gap_percent`, `matched_required_skills`, `missing_required_skills`, `matched_preferred_skills`, `missing_preferred_skills`, `prioritized_gaps`, `updated_at` | Unique index on `(user_id, job_id)`. |
| `learning_roadmaps` | `app/models/learning_roadmap.py` | `user_id`, `job_id`, `roadmap_phases`, `recommended_certifications`, `match_improvement_simulation`, `completed_skills`, `updated_at` | Unique index on `(user_id, job_id)`. |
| `skill_forecasts` | `app/models/skill_forecast.py` | `skill`, `skill_display`, `category`, `sub_categories`, `horizon`, `current_demand`, `predicted_demand`, `lower_bound`, `upper_bound`, `confidence_label`, `trend`, `trend_label`, `growth_rate`, `relative_growth`, `model_name`, `mae`, `rmse`, `mape`, `reliability`, `historical_rates`, `periods`, `forecast_periods`, `forecast_rates`, `forecast_lower_bounds`, `forecast_upper_bounds`, `model_comparisons`, `all_model_predictions`, `algorithm_version`, `updated_at` | Unique index on `skill`. Schema conflict with `admin.py`'s `6M` writer. |
| `dataset_metadata` | `app/models/dataset_metadata.py` | `version`, `source`, `total_records`, `valid_jobs`, `duplicate_count`, `status`, `ingested_at` | Unique index on `version`. |
| `user_job_actions` | `app/models/user_job_action.py` | `user_id` (str), `job_id` (str), `action`, `notes`, `created_at` (ISO str), `updated_at` (ISO str) | Crashes if DB is `None` (no fallback). Stores `user_id` as string instead of `ObjectId` (inconsistent with other collections). |

---

## 4. How Skill Extraction, Scoring, Forecasting & Salary Actually Work (Hardcoded / Synthetic / Mock Flags)

1. **Skill Extraction (`app/services/extraction_service.py`):**
   - Pure regex/keyword dictionary lookup against `app/data/skills.json` (with an inline fallback dictionary if missing).
   - No contextual NLP, no sentence-level evidence stored per skill, no DOCX support.
2. **Resume & ATS Scoring (`app/services/scoring_service.py`):**
   - Deterministic rule-based point sums (0–100).
   - **Doc mismatch:** `README.md` lists Contact 15 / Education 20 / Skills 25 / Projects 15 / Certs 10 / Experience 15, while code actually uses **Contact 10 / Education 10 / Skills 20 / Projects 20 / Certs 10 / Experience 15 / Structure 10 / Keywords 5**.
3. **Job Matching / Role Scores (`app/services/job_matching.py`):**
   - Deterministic 6-component score (Required 40%, Preferred 10%, Experience 15%, Education 10%, Role 15%, Location 10%) blended 60/40 with `all-MiniLM-L6-v2` cosine similarity when the model is ready.
   - **Logic bugs / hardcoded inflations:**
     - Line 112: `if "fresher" in job_exp or "0-2" in job_exp or "student" in cand_exp or "fresher" in cand_exp: exp_pct = 100.0` → **any student/fresher gets 100% experience match even on a 5+ year Senior job!**
     - Missing `required_skills` → `req_pct = 100.0`.
     - Missing `preferred_skills` → `pref_pct = 100.0`.
     - Missing education → `edu_pct = 75.0`.
     - Missing `preferred_job_role` → `role_pct = 75.0`.
     - When `ai_available` is `False`, `weighted_deterministic` is still computed as `0.60 * deterministic_score` even though `final_match_score = deterministic_score`.
4. **Learning Roadmap (`app/services/learning_roadmap.py`, `app/routes/skill_gap.py`):**
   - Static hardcoded `RESOURCE_MAP` dict; no skill prerequisite graph or topological sort.
   - `skill_gap.py:111`: hardcoded fallback `current_score = 75` when `match_analysis` is falsy.
5. **Skill Demand Forecasting (`app/services/forecasting/*`, `app/routes/forecasting.py`):**
   - 4 statistical models: Naive, Moving Average (`window=6`), damped Linear Trend (`0.96`), damped Exponential Smoothing (`alpha=0.35, beta=0.15, phi=0.92`). No Holt-Winters, ARIMA, MASE, or sMAPE.
   - **Hardcoded / data-integrity flags:**
     - `preprocessing.py:60`: unparseable/missing dates silently default to hardcoded **`"2026-09"`**.
     - `skill_frequency.py:69-72`: out-of-range dates are clipped into fixed window `2023-01`..`2026-11`.
     - `evaluation.py:34-49`: when `n < 4`, returns **hardcoded fake metrics** (`mae=1.5, rmse=2.0, mape=15.0` and fabricated comparisons `2.0, 2.2, 1.8`) instead of reporting insufficient data.
     - `admin.py:60,73`: trains with `horizon=3` and writes `"horizon": "6M"`, diverging from `forecasting.py`'s `36M`.
6. **Salary Prediction (`app/services/salary/model_engine.py`, `benchmarks.py`):**
   - **SYNTHETIC DATA FLAG:** `_generate_synthetic_empirical_dataset()` uses `np.random.seed(42)` with `exponential`, `choice`, and `normal(1.0, 0.04)` noise around hardcoded benchmark dicts (`DOMAIN_SALARY_BENCHMARKS`, `CURRENCY_MAP`, multipliers) to train a `RandomForestRegressor`.
   - `SalaryPredictionPage.jsx` shows a tax disclaimer, **not** a synthetic-data label — violating `AGENTS.md`.
7. **Sample Job Dataset (`backend/datasets/raw/sample_jobs.csv`):**
   - Explicitly labelled in `backend/datasets/README.md` as **synthetic benchmark dataset (30 rows)**. Used as silent fallback in `JobService.get_all_jobs()` when DB has <5 jobs.
8. **Mock Live Provider (`mock_live_provider.py`):**
   - Properly disabled (`is_configured()` returns `False`).

---

## 5. Security Problems

| Severity | Finding | Location |
| :--- | :--- | :--- |
| **CRITICAL** | **No RBAC / admin role check** on `POST /api/admin/datasets/ingest` and `POST /api/admin/forecast/train`. Any logged-in student can trigger dataset re-ingestion and overwrite `skill_forecasts`. | `backend/app/routes/admin.py`, `backend/app/models/user.py` |
| **CRITICAL** | **Unauthenticated CPU/RAM DoS endpoint** `POST /api/ai/semantic-match` runs MiniLM inference with no auth or payload size limit. | `backend/app/routes/ai.py` |
| **HIGH** | **Weak CORS origin matching:** `'localhost' in clean_origin` / `'127.0.0.1' in clean_origin` matches untrusted domains like `https://evil-localhost.com`, and `clean_origin.endswith('.vercel.app')` trusts *every* Vercel site with `supports_credentials=True` / `Access-Control-Allow-Credentials: true`. | `backend/app/__init__.py` (lines 39–47, 62–70) |
| **HIGH** | **Default secret fallbacks fail open:** `SECRET_KEY` and `JWT_SECRET_KEY` fall back to hardcoded placeholder strings; `validate_production_env()` only warns. | `backend/app/config.py` (lines 45–46, 113–124) |
| **HIGH** | **File upload hardening gaps:** No `%PDF-` magic-byte check, no Flask `MAX_CONTENT_LENGTH` (entire upload read into memory before checking size → OOM vector on 512MB Render), no canonical path-traversal check on `os.path.join(..., file_path)` in `execute_resume_analysis_pipeline`. | `backend/app/routes/resume.py`, `backend/app/config.py` |
| **MEDIUM** | **Google OAuth access-token branch** accepts OAuth2 access tokens via `userinfo` without validating `aud`/`azp` belongs to `GOOGLE_CLIENT_ID`; default `GOOGLE_CLIENT_ID` is hardcoded in `config.py`. | `backend/app/routes/auth.py` (lines 360–376), `backend/app/config.py` (line 61) |
| **MEDIUM** | **Raw exception strings returned to clients** (`str(e)` / `str(error)`) in 500/401 handlers (`__init__.py`, `auth.py`, `salary.py`). | `app/__init__.py`, `app/routes/auth.py`, `app/routes/salary.py` |
| **MEDIUM** | **Privacy & data retention:** Raw PDF stored as base64 in MongoDB AND on disk; full `raw_text` stored in `resume_analysis`; **no resume or account deletion endpoints**. | `app/routes/resume.py`, `app/models/resume.py`, `app/models/resume_analysis.py` |
| **MEDIUM** | **No rate limiting** on auth (`/login`, `/register`, `/google`), upload, or inference endpoints. | Global |
| **LOW** | **`POST /api/jobs/action`** does not validate `action` against an allowlist (`SAVED`, `APPLIED`, `INTERVIEW`, `REJECTED`, `HIDDEN`). | `backend/app/routes/job.py` |
| **LOW** | **Cross-process inconsistency** of `_AUTH_USER_CACHE` (fine on 1 Gunicorn worker, must be documented if scaled later). | `backend/app/routes/auth.py` |

---

## 6. Reuse / Fix / Redesign / New List

- **Reuse as-is:** Health/readiness endpoints, Werkzeug password hashing, JWT HS256 core flow, `AuthContext` SWR + client exp check, `Dashboard` parallel fetch, `EmbeddingService` single-thread 512MB optimization, `ResumeValidator` hard gate, `ProviderFactory` live job aggregators, `SkillRegistry` strict validation, `MockLiveJobProvider` disabled guard.
- **Fix (Phase I Stabilisation — before new features):**
  1. Add RBAC (`role` field + `@admin_required`) on `/api/admin/*`.
  2. Protect `/api/ai/semantic-match` with `@jwt_required` + input length cap.
  3. Fix CORS origin matching (exact allowlist, optional explicit regex for your own preview URLs).
  4. Enforce fail-closed production secrets in `config.py`.
  5. Harden PDF upload (`MAX_CONTENT_LENGTH`, magic bytes, canonical path check, safe error messages).
  6. Fix `job_matching.py` experience bug (`student`/`fresher` getting 100% on 5+ yr roles) and empty-list score inflation.
  7. Fix `recommended` calling `execute_resume_analysis_pipeline` without `file_data_base64`.
  8. Fix `UserJobActionModel` crash when DB is offline (`None[...]`).
  9. Fix `preprocessing.py` silent `"2026-09"` date fallback & `evaluation.py` fake metrics when `n < 4`.
  10. Fix `job.py` `/match` Tamil Nadu hard-gate mismatch vs. `/recommended` `WORLDWIDE`, and validate `POST /api/jobs/action`.
  11. Fix `salary.py` input validation, hide raw `str(e)`, and clearly label synthetic data on both API and `SalaryPredictionPage.jsx`.
  12. Align `admin.py` `/forecast/train` with `forecasting.py` (remove duplicate/divergent 6M writer).
  13. Fix `/skills/acquire` validation & cache invalidation (and separate self-declared skills from resume-extracted ones).
  14. Add resume/account deletion endpoints; update `backend/.env.example`, `DEPLOYMENT.md`, and `README.md` scoring table.
- **Redesign (Phase II Core Modules):**
  - Module 1: Resume extraction (keep regex baseline, add DOCX + contextual extraction + sentence evidence).
  - Module 2: Career recommendations (5 roles + TF-IDF/BM25/skill overlap/SBERT/hybrid comparison + role-specific weights).
  - Module 3: Learning roadmap (prerequisite graph + topological sort + adaptive updates + verified resource file).
  - Module 4: Forecasting (chronological backtesting, MASE/sMAPE, real dataset audit, location breakdown, "not enough data" guard).
  - Module 6: Salary intelligence (descriptive stats unless genuine labelled dataset is sourced).
- **New (Phase II Modules & Features):**
  - Mock Interview, Explainable AI Career Advisor / Unified Employability Dashboard, Career Twin, What-If Simulator, Skill Proof, Placement Drive Intelligence, Job Application Analyzer, Daily Career Missions, Skill Drift Detector, Communication Coach, Anonymous Peer Benchmarking (cohort ≥ 10), Proactive Opportunity Agent, CareerLens AI Mentor (RAG + tool calling).

---

## 7. Bugs Ordered by Severity

1. **[CRITICAL]** Any authenticated user can call `/api/admin/datasets/ingest` and `/api/admin/forecast/train`.
2. **[CRITICAL]** `POST /api/ai/semantic-match` is unauthenticated (DoS / RAM exhaustion risk).
3. **[HIGH]** CORS allows `https://evil-localhost.com` and any `*.vercel.app` origin with credentials.
4. **[HIGH]** `SECRET_KEY` / `JWT_SECRET_KEY` fall back to known placeholder strings without failing closed in production.
5. **[HIGH]** Resume upload lacks `MAX_CONTENT_LENGTH`, magic-byte check, and canonical path-traversal check.
6. **[HIGH]** `job_matching.py:112` awards 100% experience score to students/freshers on 5+ year Senior jobs.
7. **[HIGH]** `job.py` `/recommended` passes `r_doc` without `file_data_base64` into `execute_resume_analysis_pipeline`.
8. **[HIGH]** `salary` module presents a `RandomForestRegressor` trained on synthetic random data without a synthetic-data disclaimer in API/UI.
9. **[MEDIUM]** `evaluation.py:34-49` returns fabricated MAE/RMSE/MAPE numbers when `n < 4`.
10. **[MEDIUM]** `preprocessing.py:60` silently assigns `"2026-09"` to undated jobs.
11. **[MEDIUM]** `UserJobActionModel.get_collection()` throws `TypeError` when MongoDB is disconnected.
12. **[MEDIUM]** `job.py` `/match` enforces Tamil Nadu hard gate while `/recommended` uses `WORLDWIDE`; live ephemeral jobs return 404 on `/match`, `/gap`, `/roadmap`.
13. **[MEDIUM]** `admin.py` `/forecast/train` writes conflicting `"horizon": "6M"` documents with `horizon=3` predictions.
14. **[MEDIUM]** `/api/skills/acquire` mixes self-declared skills into resume-extracted `technical_skills` and doesn't clear `_RECOMMENDATIONS_CACHE`.
15. **[MEDIUM]** Google OAuth access-token branch doesn't verify token audience/client_id.
16. **[LOW]** Raw `str(e)` leaked in API error responses; `POST /api/jobs/action` doesn't validate action enum.
17. **[LOW]** `README.md` scoring weights & `DEPLOYMENT.md` `spaCy` instructions contradict current code.
18. **[LOW]** Unused models/collections (`skills`, `user_skills`, `job_skills`) and unused index field (`resumes.is_active`).
