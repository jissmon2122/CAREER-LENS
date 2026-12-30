# CareerLens 2.0 Deployment Guide

Target topology: **Vercel** (frontend) + **Render 512 MB** (backend) + **MongoDB Atlas** (database).

## 1. Backend (Render Web Service)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn wsgi:app --workers 1 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT`
  - **Why 1 worker:** `all-MiniLM-L6-v2` + PyTorch must load only once per container to stay within 512 MB RAM.
- **Required Environment Variables (see `backend/.env.example`):**
  - `FLASK_ENV=production`
  - `SECRET_KEY` and `JWT_SECRET_KEY` (strong unique values — production startup fails closed on default placeholders)
  - `MONGO_URI` and `DATABASE_NAME`
  - `CORS_ORIGINS=https://your-frontend.vercel.app`
  - `GOOGLE_CLIENT_ID`
  - `AI_ENABLED=true`, `AI_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2`
  - `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `TOKENIZERS_PARALLELISM=false`
  - Job providers: `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`; optional `JOOBLE_API_KEY`, `INDIANAPI_API_KEY`
  - Optional future LLM keys: `OPENAI_API_KEY` / `GEMINI_API_KEY` / `LLM_API_KEY` (current build uses labelled deterministic fallbacks even if keys are present)
- **Health Checks:**
  - Liveness: `/health/live`
  - Readiness: `/health/ready`

## 2. Frontend (Vercel)
- **Root Directory:** `frontend`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **Environment Variable:** `VITE_API_BASE_URL=https://your-backend.onrender.com`
- **COOP Header:** `frontend/vercel.json` sets `Cross-Origin-Opener-Policy: same-origin-allow-popups` for Google OAuth popups.

## 3. Local Development
### Backend
```bash
cd backend
.\venv\Scripts\python.exe run.py
```
### Frontend
```bash
cd frontend
npm run dev
```
*(On Windows PowerShell with restricted execution policy, run npm commands via `cmd /c "npm run build"`.)*
