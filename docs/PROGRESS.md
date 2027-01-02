# CareerLens — Progress & Readiness Tracker

**Last updated:** 2027-01-02  
**Architecture:** Exactly **7 Core Modules** + **10 Integrated Additional Features** (preserving existing React 18 + Vite, Flask, PyMongo/MongoDB Atlas, Sentence-BERT `all-MiniLM-L6-v2` stack).

## Separate Readiness Summary (Honest — No Inflated Percentages)

| Dimension | Status | Evidence / Remaining Gaps |
| --- | --- | --- |
| **Implementation** | Core & 10 features implemented | All 7 modules + 10 features have working backend APIs & React pages (SkillProof assessments/certs, ATS vs JD, Projects, Free vs Paid resources, Mock Interview w/ difficulty + mixed + follow-ups + optional Web Speech voice, Progress Tracker, Placement checker, Career Twin, What-If, Mentor AI). |
| **Testing (Automated)** | Passed (isolated) | 7 unit/integration suites covering RBAC, CORS, uploads, misleading resume claims, SkillProof 7 statuses, cert expiry/suspicion, server-side quiz grading, job-matching interconnection, forecasting guards, and frontend Vite build. |
| **Validation (Research Metrics)** | Partially blocked | Phase I reported preliminary metrics (Resume P: 93.53%, R: 97.55%, F1: 95.50%; Job P@5: 87%, R@5: 85%, NDCG@5: 0.95). Phase II does **not** claim improved metrics because human-labelled Phase II eval datasets and real labelled salary data do not exist yet. |
| **Documentation** | Up to date | `AUDIT.md`, `PLAN.md`, `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `MODEL_EVALUATION.md`, `DEPLOYMENT_GUIDE.md`, `FORECAST_DATASET_AUDIT.md`, `PROGRESS.md`. |
| **Deployment Readiness** | Ready for Render 512 MB + Vercel (with external keys noted) | Single-worker Gunicorn + lazy-loaded MiniLM keeps RAM safe; `JOOBLE_API_KEY`, `INDIANAPI_API_KEY`, LLM API keys, and third-party certificate issuer APIs are not configured in local `.env` (clear fallbacks active). |

## New SkillProof & Phase II Enhancements (2027-01-02)
- **Aspirational claim filtering** in `backend/app/services/resume_intelligence_service.py` — sentences like `"I want to learn Python"` are excluded from `technical_skills` and tracked under `aspirational_mentions_excluded`.
- **Evidence strength tagging** (`project_or_experience`, `certification`, `resume_claimed`).
- **Feature 3 — SkillProof Engine** (`skill_assessments_bank.json`, `models/skill_proof.py`, `services/skill_proof_service.py`, `routes/skill_proof.py`, `SkillProofPage.jsx` at `/dashboard/skillproof`):
  - All 7 canonical statuses (`Resume Claimed`, `Evidence Submitted`, `Assessment Pending`, `Verified`, `Partially Verified`, `Not Verified`, `Verification Unavailable`).
  - Internal assessments for **Python, SQL, Machine Learning, Power BI** × **Beginner, Intermediate, Advanced** (48 questions total, answer keys never exposed, server-side graded, retakes allowed).
  - External certification verification (`.pdf`/`.docx`/`.txt` or metadata) with expiry, missing-metadata, and suspicious-marker flagging; never falsely claims issuer API verification or practical proficiency.
  - **Live interconnection:** Passing a SkillProof assessment updates `skill_verifications`, clears cached recommendations, feeds `verified_matched_skills` / `unverified_matched_skills` (+ up to 3.0 confidence pts) into `JobMatchingEngine`, and updates Employability Readiness (now 6 components) & Progress Tracker.
- **Feature 4 — ATS Resume vs. Job Description Analyser** (`POST /api/resume/ats-match`, `AtsJdMatcher.jsx` on Dashboard).
- **Feature 6 — Portfolio Projects** (`project_catalog.json`, `GET /api/careers/projects`, `ProjectsAndResourcesPanel.jsx`).
- **Feature 7 — Free vs Paid Verified Resources** (`GET /api/careers/resources?cost=all|free|paid`, HTTPS official docs & certification providers only).
- **Feature 2 — Mock Interview Enhancements** (`difficulty` selector, `mixed` mode, dynamic `follow_up_question`, optional browser Web Speech API voice dictation, honest personality/confidence disclaimer).
- **Feature 10 — Personal Career Progress Tracker** (`GET /api/progress/overview`, `ProgressTrackerPage.jsx` at `/dashboard/progress`).

## External Blockers & Not Run
- Human-labelled evaluation JSONL files (`resume_skills_labelled.jsonl`, `career_recommendations_labelled.jsonl`) not yet created.
- Real labelled salary dataset not yet loaded (`is_synthetic_data: true` warning remains active).
- Automated external certificate issuer APIs (e.g. Credly/NPTEL/AWS live APIs) not configured.
- Live MongoDB Atlas write tests and live browser click-through E2E tests not executed in this environment.
