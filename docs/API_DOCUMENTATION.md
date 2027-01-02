# CareerLens 2.0 API Documentation

Base URL: `/api` (health checks also at `/health`, `/health/live`, `/health/ready`).
Protected routes require `Authorization: Bearer <JWT>`. Admin routes additionally require `role="admin"`.

## Health & Auth
- `GET /api/health/live` — liveness check (no DB dependency).
- `GET /api/health/ready` — verifies MongoDB connectivity and AI availability.
- `POST /api/auth/register` — public signup (always creates `role="student"`).
- `POST /api/auth/login` / `POST /api/auth/google` — returns JWT + safe user profile.
- `GET /api/auth/me` — authenticated session check.

## Resume Intelligence (Module 1)
- `POST /api/resume/upload` — PDF/DOCX upload (5 MB max, magic-byte check, UUID storage).
- `GET /api/resume/my-resumes` — owner-scoped list.
- `POST /api/resume/analyze/<resume_id>` — hybrid extraction with sentence evidence, missing sections, weak descriptions.
- `GET /api/resume/analysis/<resume_id>` — fetch saved analysis (includes `aspirational_mentions_excluded`).
- `POST /api/resume/ats-match` — `{ job_description, resume_id? }` compares resume vs. pasted JD (matched/missing keywords, section feedback, formatting tips).
- `DELETE /api/resume/<resume_id>` — owner-scoped resume + analysis deletion.

## SkillProof Verification Engine (Feature 3)
- `GET /api/skillproof/status` — unified 7-status verification matrix (`Resume Claimed`, `Evidence Submitted`, `Assessment Pending`, `Verified`, `Partially Verified`, `Not Verified`, `Verification Unavailable`) + excluded aspirational mentions.
- `GET /api/skillproof/assessments` — catalog of Python, SQL, Machine Learning, and Power BI assessments across Beginner, Intermediate, and Advanced + user attempt history.
- `GET /api/skillproof/assessments/<skill>/<level>` — quiz questions without answer keys.
- `POST /api/skillproof/assessments/submit` — `{ skill, level, answers }` grades server-side, updates `skill_verifications`, and clears cached recommendations so job matching & readiness update immediately.
- `POST /api/skillproof/certificates` — multipart file (`.pdf`/`.docx`/`.txt`) or JSON metadata; detects expired/suspicious/incomplete docs; never falsely claims issuer API verification.
- `GET /api/skillproof/certificates` — owner-scoped submitted certificates.

## Career Recommendations, Projects & Resources (Module 4 + Features 5–7)
- `GET /api/careers/roles` — canonical role catalog.
- `GET /api/careers/recommendations?method=hybrid|skill_overlap|tfidf|bm25|sbert` — returns top roles with score breakdowns, matched/missing/transferable skills, and resume evidence.
- `GET /api/careers/history` — saved recommendation snapshots.
- `GET /api/careers/projects?role_id=<id>` — curated practical portfolio projects with stages and suggested GitHub layout.
- `GET /api/careers/resources?cost=all|free|paid&skill=<name>` — curated official docs & certifications separated into Free vs Paid Exam.

## Progress Tracker (Feature 10)
- `GET /api/progress/overview` — centralized counts, SkillProof verified coverage, readiness components, interview trend, and assessment trend.

## Adaptive Learning Roadmap (Module 3)
- `GET /api/roadmap/adaptive/<role_id>?hours_per_week=8` — topologically sorted prerequisite DAG with dynamic unlocks, revision flags (`< 60%`), weekly/monthly plans, verified HTTPS resources.
- `POST /api/roadmap/progress` — `{ skill, status }` (`not_started` | `in_progress` | `completed`).
- `POST /api/roadmap/assessment` — `{ skill, score, notes }`.

## Forecasting (Module 4)
- `GET /api/forecasting/audit-dataset` — real MongoDB date range, gaps, monthly counts per skill.
- `GET /api/forecasting/locations` — city counts from stored postings.
- `GET /api/forecasting/skill/<skill>` — strict skill validation (HTTP 400 on unrecognized terms) + chronological forecast with MAE/RMSE/MASE/sMAPE where sufficient observations exist.

## Mock Interview & Communication Coach (Module 5 + Feature 8)
- `POST /api/interview/sessions` — `{ role_id, category, count }`.
- `POST /api/interview/answer` — `{ session_id, question, answer, keywords }`.
- `GET /api/interview/history` — owner-scoped sessions and evaluations.
- `POST /api/interview/communication-feedback` — `{ mode, text }`.

## Employability, Career Twin, What-If & Skill Proof (Module 7 + Features 1–3)
- `GET /api/employability/summary?role_id=<id>` — composite practice readiness with per-component explanations and non-hiring disclaimer.
- `GET /api/career-twin`, `PUT /api/career-twin`, `DELETE /api/career-twin` — consented profile prefs (delete supported).
- `POST /api/simulator/what-if` — `{ add_skills, target_role_id }` (read-only simulation; never mutates real resume).
- `GET /api/skill-proof` — honest evidence tiers (`externally_verified: false`).

## Placement Intelligence (Feature 4)
- `POST /api/placement/analyze` — `{ notice_text, cgpa?, active_backlogs?, degree?, graduation_year? }` → conservative `Met` / `Not met` / `Could not determine`.
- `GET /api/placement/drives` — owner-scoped history.

## Career Operations & Mentor (Features 5–7, 9–10 + AI Mentor)
- `GET /api/applications`, `POST /api/applications`, `DELETE /api/applications/<app_id>`.
- `GET /api/missions/today`, `POST /api/missions/complete`.
- `GET /api/skill-drift` — returns `INSUFFICIENT_DATA` unless ≥ 4 months and ≥ 10 jobs per half exist.
- `GET /api/benchmarking` — returns `hidden: true` with no percentile whenever cohort `< 10`.
- `GET /api/opportunity-agent/feed` — verified DB/provider matches with source, date, and `requires_user_approval: true`.
- `POST /api/mentor/chat`, `GET /api/mentor/history` — grounded in user's stored data; returns `pending_confirmation` for profile-change intents.

## Admin & AI
- `POST /api/admin/datasets/ingest` (`@admin_required`).
- `POST /api/admin/forecast/train` (`@admin_required`).
- `POST /api/ai/semantic-match` (`@jwt_required`, bounded payload length).
