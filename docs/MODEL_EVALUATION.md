# CareerLens 2.0 Model Evaluation & Data Honesty Report

This document records **only real verified outputs** and explicitly flags every metric that cannot yet be computed due to missing human-labelled data.

## Module 1 — Resume Intelligence
- **Implementation:** Hybrid rule-based baseline + contextual skill extraction with sentence-level evidence, PDF + DOCX extraction (`python-docx`).
- **Evaluation Harness:** `backend/scripts/evaluate_resume_extraction.py`
- **Labelling Format:** `backend/datasets/resume_eval_format.md`
- **Status:** **Blocked on human-labelled dataset** (`backend/datasets/eval/resume_skills_labelled.jsonl` does not exist yet). Precision, Recall, and F1 are **NOT fabricated or reported**.

## Module 2 — Multi-Career Recommendation
- **Implementation:** Compares `hybrid`, role-weighted `skill_overlap`, `tfidf`, `bm25`, and `sbert` (`all-MiniLM-L6-v2`) across 10 canonical roles.
- **Sanity Verification:** Automated regression test confirms an AI Engineer resume ranks `AI Engineer` #1 rather than `Data Analyst` solely due to sharing `Python` (`backend/test_module2_career_recommendations.py`).
- **Evaluation Harness:** `backend/scripts/evaluate_career_recommendations.py`
- **Labelling Format:** `backend/datasets/career_eval_format.md`
- **Status:** **Blocked on human-labelled dataset** (`backend/datasets/eval/career_recommendations_labelled.jsonl` does not exist yet). Precision@5, Recall@5, NDCG@5, and MAP@5 are **NOT fabricated or reported**.

## Module 3 — Adaptive Learning Roadmap
- **Algorithm:** Kahn's topological sort with cycle detection over curated prerequisite DAG (`backend/app/data/verified_resources.json`), dynamic unlocks, and revision triggers when assessment score `< 60%`.
- **Verification:** `backend/test_module3_adaptive_roadmap.py` (verifies prerequisite ordering, cycle detection, HTTPS URLs).

## Module 4 — Skill-Demand Forecasting
- **Live MongoDB Atlas Audit (`docs/FORECAST_DATASET_AUDIT.md`, read-only):**
  - `5,701` records spanning `2019-05` to `2026-12` (`86` observed months, `6` gaps).
  - Severe ingestion skew: `2026-09` holds `2,616` jobs (`45.9%`).
  - Only `5` of `744` unique skills reach 24 observed months.
- **Metrics Supported:** Chronological backtesting reports **MAE**, **RMSE**, **MASE**, **sMAPE** (returns `None` when `n < 6` instead of fabricated metrics).
- **Models Intentionally Skipped:** **Holt-Winters**, **LSTM**, and **GRU** are skipped because the skewed, sparse time series lacks two reliable, unskewed seasonal cycles per skill; deep models would overfit ingestion bursts.
- **Synthetic Data Note:** `backend/datasets/raw/sample_jobs.csv` (30 rows, single month `2026-08`) is synthetic and excluded as evidence of real market trends.

## Module 5 — Mock Interview & Communication Coach
- **Mode:** Transparent deterministic rubric evaluation (`relevance_and_concepts`, `completeness`, `structure_and_clarity`, `concrete_examples`). Live LLM evaluation is NOT yet enabled.
- **Fairness:** Evaluates written text content and structure only — never accent, gender, or personal characteristics.
- **Label:** Practice assessment feedback only, not hiring probability.

## Module 6 — Salary Intelligence
- **Status:** Existing model relies on **synthetic generated salary data** (`is_synthetic_data: True`).
- **Action Taken:** Explicitly labelled in API payloads and UI warning banner. A real validated salary regression model (MAE, RMSE, R²) is **blocked until genuine labelled salary data is acquired**.

## Automated Isolated Test Suites
Run from `backend/` using `.\venv\Scripts\python.exe <test_file>`:
- `test_phase1_stabilisation.py`
- `test_module1_resume_intelligence.py`
- `test_module2_career_recommendations.py`
- `test_module3_adaptive_roadmap.py`
- `test_module4_forecasting.py`
- `test_phase2_suite.py`
*(See `docs/PROGRESS.md` for exact latest pass/fail counts.)*
