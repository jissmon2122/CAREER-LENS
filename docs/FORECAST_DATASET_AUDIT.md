# Module 4 — Real Forecasting Dataset Audit

**Run date:** 2026-12-30  
**Script:** `backend/scripts/audit_forecasting_dataset.py` (read-only; zero DB writes)

## 1. MongoDB Atlas `jobs` Collection (Real Ingested Data)
- **Total records:** `5,701` (`5,701` valid dates, `0` missing/unparseable)
- **Date range:** `2019-05` to `2026-12` (`86` distinct months observed)
- **Missing months (gaps):** `2019-07`, `2019-08`, `2020-03`, `2020-04`, `2020-06`, `2021-06` (6 gaps)
- **Critical sampling-skew observation:** Nearly half of all postings (`2,616` / `5,701` = **45.9%**) fall in **`2026-09`** alone (`2026-08`: 699, `2026-10`: 670, `2026-05`: 333, `2026-07`: 245, `2026-11`: 167), while most months in 2019–2025 contain only 1–20 jobs.
- **Unique normalized skills:** `744`
- **Top skills by distinct observed months:**
  - `python`: 39 | `seo`: 34 | `recruitment`: 31 | `digital marketing`: 29 | `compliance`: 26
  - `talent acquisition`: 22 | `sourcing`: 22 | `css`/`react`/`html`/`javascript`: 21 | `gst`: 20
  - `excel`: 19 | `onboarding`: 17 | `sql`/`c`: 16 | `manufacturing`: 15 | `tally`: 14 | `machine learning`/`django`: 13
- **Cities (jobs / distinct months):**
  - Bengaluru: 806 / 57 | Mumbai: 523 / 44 | Chennai: 275 / 36 | Hyderabad: 260 / 29
  - Pune: 184 / 35 | Delhi: 197 / 28 | Noida: 143 / 22 | Remote: 112 / 3 | Other: 3,201 / 71

## 2. `backend/datasets/raw/sample_jobs.csv` (Synthetic Benchmark)
- **Total records:** `30` (explicitly synthetic)
- **Date range:** `2026-08` to `2026-08` (`1` month only) — **not usable for forecasting**.

## 3. Modeling Decision & Justification
- **Implemented:** Naive baseline, Moving Average (6-month window), damped Linear Trend, damped Exponential Smoothing — evaluated with **chronological splits & expanding-window backtesting**, reporting **MAE, RMSE, MASE, and sMAPE**.
- **Not-enough-data rule:** Skills with `< 6` historical points (or `< 4` in strict validation) return `metrics: null` and `reliability: "INSUFFICIENT_DATA"` — **never fabricated metrics**.
- **Why seasonal (Holt-Winters) & Deep Learning (LSTM / GRU) are skipped:**
  1. The span contains 6 missing months and extreme collection-date skew (`2026-09` ingestion spike).
  2. Only 5 of 744 skills reach 24 observed months (and 0 reach dense continuous 36-month samples without sparsity).
  3. Training LSTM/GRU on sparse, collection-skewed counts would learn scraper timing rather than real labor-market seasonality.
