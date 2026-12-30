# Human-Labelled Career Recommendation Evaluation Format

CareerLens 2.0 **never fabricates relevance labels**. To report genuine **Precision@5, Recall@5, NDCG@5, and MAP@5** comparing `hybrid`, `skill_overlap`, `tfidf`, `bm25`, and `sbert`, create a human-labelled JSONL file at:

```text
backend/datasets/eval/career_recommendations_labelled.jsonl
```

Each line represents one anonymised resume and the role IDs judged genuinely relevant by a human reviewer (from `backend/app/data/career_roles.json`):

```json
{"id": "cand_001", "text": "Built NLP transformers and PyTorch classifiers...", "technical_skills": ["Python", "PyTorch", "NLP", "Deep Learning"], "relevant_role_ids": ["ai_engineer", "ml_engineer"]}
{"id": "cand_002", "text": "Designed Power BI dashboards and SQL ETL pipelines...", "technical_skills": ["SQL", "Power BI", "Excel", "ETL"], "relevant_role_ids": ["data_analyst", "bi_analyst"]}
```

## Supported `role_id` values
`software_developer`, `data_analyst`, `data_scientist`, `ai_engineer`, `ml_engineer`, `business_analyst`, `bi_analyst`, `cloud_engineer`, `devops_engineer`, `cybersecurity_analyst`.

## Run Evaluation
From `backend/`:
```powershell
.\venv\Scripts\python.exe scripts\evaluate_career_recommendations.py
```
