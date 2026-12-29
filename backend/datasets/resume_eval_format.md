# Hand-Labelled Resume Extraction Evaluation Format

CareerLens 2.0 **never fabricates evaluation labels**. To measure real Precision, Recall, F1, and extraction latency comparing the Phase I regex baseline (`ExtractionService.extract_skills`) against the Module 1 contextual extractor (`ResumeIntelligenceService.extract_skills_contextual`), create a hand-labelled JSONL file at:

```text
backend/datasets/eval/resume_skills_labelled.jsonl
```

Each line must be a valid JSON object representing one real/consented or team-authored resume:

```json
{"id": "res_001", "text": "Built REST APIs using Python and Flask. No experience with Java.", "expected_technical_skills": ["Python", "Flask", "REST API"], "expected_soft_skills": []}
{"id": "res_002", "text": "Analyzed sales datasets in SQL and Power BI. Strong communication skills.", "expected_technical_skills": ["SQL", "Power BI"], "expected_soft_skills": ["Communication"]}
```

## Field Definitions
- `id` (string): Unique identifier for the test resume (do NOT put real student names, emails, or phone numbers).
- `text` (string): Anonymised extracted resume text.
- `expected_technical_skills` (array of strings): Canonical skill names from `backend/app/data/skills.json` that the human labeller confirms are genuinely present (exclude negated statements like `"No experience with Java"`).
- `expected_soft_skills` (array of strings, optional): Human-confirmed soft skills.

## Run Evaluation
From `backend/`:
```powershell
.\venv\Scripts\python.exe scripts\evaluate_resume_extraction.py
# Or pass a custom file path:
.\venv\Scripts\python.exe scripts\evaluate_resume_extraction.py path\to\your_labels.jsonl
```

Do **not** commit real students' personal resumes to GitHub. Keep evaluation sets anonymised.
