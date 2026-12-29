# CareerLens 2.0 — Implementation Plan

**Created:** 2026-12-29  
**Source of truth:** `docs/SPEC.md` and `docs/AUDIT.md`  
**Strategy:** Incremental modular-monolith expansion on top of Phase I. Every module ships with backend → model/service → frontend → tests → `docs/PROGRESS.md` update.

---

## Tier 1 — Stabilisation (Phase I Baseline, in progress)
- Fix the 8 Critical & High bugs from `docs/AUDIT.md` (RBAC on `/api/admin/*`, auth + size limits on `/api/ai/semantic-match`, exact CORS allowlist, fail-closed production secrets, PDF upload magic-byte + `MAX_CONTENT_LENGTH` + path-traversal guards, `job_matching.py` experience scoring bug, `/recommended` full resume doc fetch, explicit synthetic-data labeling in Salary module).
- **Done when:** `backend/test_phase1_stabilisation.py` passes (offline/isolated from Atlas) and `frontend` builds cleanly.

---

## Tier 2 — MVP (Core Modules 1–4)

| Module | Scope | Dependencies | Data Needed (Source & Licence) | API Endpoints | MongoDB Collections | Proposed Owner | Testable "Done When" |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Module 1: Resume Intelligence** | Keep regex baseline; add DOCX upload (`python-docx`, needs approval before install), contextual extraction + normalised skill taxonomy + sentence-level evidence per skill, missing-section & weak-bullet feedback. | Phase I stabilisation; optional approval for `python-docx`. | Hand-labelled resume test set for P/R/F1 (user-provided; **do not generate labels**). Skill taxonomy from `app/data/skills.json` (+ optional ESCO — EU public licence, CC BY 4.0 check). | Extend `/api/resume/upload`, `/api/resume/analyze/<id>`, `/api/resume/analysis/<id>`; add `DELETE /api/resume/<id>`. | `resumes`, `resume_analysis`, `skill_taxonomy` | Primary DL/NLP | PDF & DOCX upload work end-to-end; spoofed/corrupt files return clear 400 error; every extracted skill carries supporting sentence; eval script prints baseline vs. contextual P/R/F1 & latency. |
| **Module 2: Multi-Career Recommendation** | Compare TF-IDF, BM25, skill overlap, Sentence-BERT, and weighted hybrid. Return top 5 roles with score breakdown, matched/missing/transferable skills, and resume evidence. Role-specific weights. | Module 1 taxonomy & evidence; role definitions (`career_roles`). | Human-labelled resume→role relevance set (**blocked** for P@5/R@5/NDCG@5/MAP@5 until provided). ESCO / O*NET role-skill mappings (check CC BY / CC0 licences). | `GET /api/careers/roles`, `POST /api/careers/recommend`, `GET /api/careers/recommendations`. | `career_roles`, `career_recommendations` | Primary DL/NLP | AI Engineer resume is **not** ranked as Data Analyst solely due to Python overlap (unit test); returns 5 roles with full breakdown & evidence; eval script runs cleanly on labelled JSONL when supplied. |
| **Module 3: Adaptive Learning Roadmap** | Prerequisite DAG + topological sort; recalculate on completion or low assessment score; weekly/monthly plan from available hours; curated verified resource links only. | Module 1 & 2; verified resource JSON (`backend/app/data/verified_resources.json`). | Curated list of real official docs/free courses/cert issuers (manually verified HTTP URLs — never fabricated). | `GET /api/roadmap/<role_id>`, `POST /api/roadmap/progress`, `POST /api/roadmap/assessment-result`. | `learning_roadmaps`, `learning_progress`, `assessments` | Yashika (UI) + Primary DL (graph) | Cycle-free DAG sorted topologically; completing a skill unlocks dependents & updates profile separately from resume-extracted skills; low quiz score inserts prerequisite/revision step; all links live in curated JSON. |
| **Module 4: Advanced Skill-Demand Forecasting** | Audit real dataset date range, gaps, and monthly counts per skill & city **before** modeling. Remove fake `n<4` metrics & `"2026-09"` date fallback. Chronological splits + backtesting; Naive, MA, Linear, Exp Smoothing; seasonal/ARIMA/ML/DL only if data supports. Metrics: MAE, RMSE, MASE, sMAPE. | Real timestamped `jobs` history in MongoDB. | Live permitted job APIs (Adzuna configured; Jooble/IndianAPI need keys) + historical ingestion stored in `skill_demand_history`. **Blocked for multi-year seasonal / LSTM / city forecasts until sufficient monthly history exists.** | Extend `/api/forecasting/skill/<name>`, `/api/forecasting/locations`, `/api/forecasting/audit-dataset`. | `skill_forecasts`, `skill_demand_history` | Jissmon | Dataset audit script reports exact date range, gaps, points per skill & city; backtesting reports real MAE/RMSE/MASE/sMAPE; skills with insufficient data return `"INSUFFICIENT_DATA"` instead of fabricated metrics. |

---

## Tier 3 — Next (Modules 5–7 & Core Distinctive Features)

| Module / Feature | Dependencies | Data Needed / Blockers | API Endpoints | Collections | Proposed Owner | Testable "Done When" |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Module 5: Mock Interview** | Optional LLM API key (fallback: deterministic rubric evaluator). | Question bank (technical/HR/project/behavioural); optional `LLM_API_KEY`. | `/api/interview/sessions`, `/api/interview/answer`, `/api/interview/history` | `interview_sessions`, `interview_answers` | Primary DL + Yashika | Rubric scores with feedback & disclaimer ("practice feedback, not hiring probability"); no accent/demographic scoring. |
| **Module 6: Salary Intelligence** | Genuine labelled salary dataset (**currently blocked** — existing model uses synthetic data). | Public verified salary dataset (e.g. Kaggle/govt surveys with licence documented). Until provided: **descriptive stats + clear synthetic/benchmark warning only**. | Extend `/api/salary/*` | `salary_records` | Jissmon | Either trained on real labelled dataset (MAE/RMSE/R² reported) OR explicitly descriptive-only with source & licence shown. |
| **Module 7: Explainable Advisor & Employability Dashboard** | Modules 1–5. | Aggregated user profile & scores. | `/api/advisor/explain`, `/api/employability/summary` | Reads existing collections | Primary DL + Yashika | Every displayed score has structured explanation; explicitly labelled not a hiring probability. |
| **Feature 1: Career Twin** | Modules 1–5, consent flag. | User profile & consent. | `/api/career-twin`, `/api/career-twin/consent` | `career_twin_profiles`, `student_profiles` | Primary DL + Yashika | Updates automatically on skill/project/role change; user can view/export/delete. |
| **Feature 2: What-If Simulator** | Module 2 & Feature 1. | Role/skill matrices. | `POST /api/simulator/what-if` | Stateless / optional log | Primary DL | Simulating new skills/role shows delta in gaps & compatibility without mutating real profile. |
| **Feature 4: Placement Drive Intelligence** | Module 1 PDF/DOCX extraction. | User-uploaded placement notices. | `POST /api/placement/analyze`, `GET /api/placement/drives` | `placement_drives` | Mohana Krishnaa | Every criterion marked **Met / Not met / Could not determine**; missing info never assumed eligible. |

---

## Tier 4 — Stretch (Remaining Distinctive Features & AI Mentor)

| Feature | Key Rules / Blockers | Collections | Proposed Owner |
| :--- | :--- | :--- | :--- |
| **Feature 3: Skill Proof & Evidence** | Distinguish self-declared, resume-supported, assessment-demonstrated, project-demonstrated, certified (never claim fake verification). | `assessments`, `user_skills` | Mohana Krishnaa |
| **Feature 5: Job Application Analyzer** | Never infer employer rejection reason without actual employer feedback. | `applications` | Mohana Krishnaa + Yashika |
| **Feature 6: Adaptive Daily Missions** | Adjust difficulty from logged performance; streak tracking. | `daily_missions` | Yashika |
| **Feature 7: Skill Drift Detector** | Driven strictly by real `skill_demand_history` observations (blocked without multi-month data). | `notifications`, `skill_demand_history` | Jissmon |
| **Feature 8: Communication Coach** | Structure/clarity feedback; never score accents. | `assessments` | Primary DL |
| **Feature 9: Anonymous Peer Benchmarking** | **Strictly hide cohorts smaller than 10 users.** Never leak individual data. | Aggregated query over `student_profiles` / `assessments` | Jissmon + Mohana |
| **Feature 10: Proactive Opportunity Agent** | Permitted configured sources only; show source & collection date; **never auto-apply or share resume without approval**. | `notifications`, `jobs` | Mohana |
| **CareerLens AI Mentor (RAG Chat)** | Answer profile questions strictly from stored user data; confirm before saving changes; clearly labelled limited fallback if no LLM key configured. | `chat_history` | Primary DL |

---

## Current Blockers
1. **Labelled evaluation datasets** missing for Module 1 (resume entity/skill labels), Module 2 (resume→role relevance labels), and Module 6 (real labelled salary records).
2. **Job provider credentials:** `JOOBLE_API_KEY` and `INDIANAPI_API_KEY` missing in local `backend/.env` (Adzuna is configured).
3. **LLM API key:** Not configured — Mock Interview & AI Mentor will run in clearly labelled deterministic fallback mode until configured.
4. **Package approval needed:** `python-docx` (for DOCX upload in Module 1) is not in `backend/requirements.txt` yet — will request approval before installing.
