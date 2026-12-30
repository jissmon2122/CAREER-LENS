# CareerLens 2.0 Architecture

CareerLens 2.0 extends Phase I as a **modular monolith** preserving the original stack:

```
React 18 + Vite (Vercel)
        │  Axios + JWT Bearer + Request Correlation ID
        ▼
Flask REST API (Render, 1 Gunicorn worker, 4 threads, 512 MB safe)
  ├── Routes (thin HTTP validation & auth decorators: @jwt_required, @admin_required)
  ├── Services (business logic, ML, NLP, forecasting, conservative placement rules)
  ├── Models (PyMongo collections + safe in-memory fallback for isolated tests)
  └── AI Singleton (lazy-loaded all-MiniLM-L6-v2, CPU single-thread PyTorch)
        │
        ▼
MongoDB Atlas (PyMongo)
```

## Key Architectural Decisions
- **Lazy singleton embeddings:** `app/ai/embedding_service.py` initializes metadata at startup (`preload=False`) and loads `sentence-transformers/all-MiniLM-L6-v2` only on first inference so Render stays within 512 MB RAM.
- **Strict honesty boundaries:**
  - Resume skills carry sentence-level evidence from uploaded PDF/DOCX text.
  - Self-declared skills are stored separately from resume-extracted skills.
  - Forecasting skips Holt-Winters, LSTM, and GRU where real Atlas history cannot justify them (see `docs/FORECAST_DATASET_AUDIT.md`).
  - Salary model explicitly flags `is_synthetic_data: True` until genuine labelled salary data is loaded.
  - Placement notice text and resume text are parsed strictly as untrusted data, never executable instructions.
  - Peer benchmarking strictly hides any cohort with `< 10` users.
  - CareerLens AI Mentor and Mock Interview clearly label deterministic fallback mode when live LLM generation is not enabled.
- **Security:** Exact CORS allowlist + localhost regex, fail-closed production secret validation, public signup forced to `role="student"`, `@admin_required` on admin ingestion/training routes, owner-scoped deletes and queries, 5 MB bounded uploads with magic-byte validation (`%PDF-` / DOCX zip).
