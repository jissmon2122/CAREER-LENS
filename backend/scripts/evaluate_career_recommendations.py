"""
Evaluation script for Module 2: Multi-Career Recommendation Engine.
Reports Precision@5, Recall@5, NDCG@5, and MAP@5 across all rankers
on a HUMAN-LABELLED JSONL test set ONLY. Never generates synthetic labels.
"""

import json
import math
import os
import sys

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app.services.career_recommendation_service import (
    CareerRecommendationService,
    SUPPORTED_METHODS,
)

DEFAULT_EVAL_PATH = os.path.join(BACKEND_ROOT, "datasets", "eval", "career_recommendations_labelled.jsonl")
FORMAT_DOC_PATH = os.path.join(BACKEND_ROOT, "datasets", "career_eval_format.md")


def precision_at_k(ranked, relevant, k=5):
    top = ranked[:k]
    return sum(1 for r in top if r in relevant) / float(k)


def recall_at_k(ranked, relevant, k=5):
    if not relevant:
        return 0.0
    top = ranked[:k]
    return sum(1 for r in top if r in relevant) / float(len(relevant))


def ndcg_at_k(ranked, relevant, k=5):
    dcg = sum(
        (1.0 / math.log2(i + 2)) for i, r in enumerate(ranked[:k]) if r in relevant
    )
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_hits))
    return (dcg / idcg) if idcg > 0 else 0.0


def ap_at_k(ranked, relevant, k=5):
    if not relevant:
        return 0.0
    hits = 0
    total = 0.0
    for i, r in enumerate(ranked[:k]):
        if r in relevant:
            hits += 1
            total += hits / float(i + 1)
    return total / float(min(len(relevant), k))


def main():
    eval_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EVAL_PATH
    if not os.path.exists(eval_path):
        print(f"[INFO] Human-labelled test set not found at: {eval_path}")
        print("[INFO] No synthetic labels were generated.")
        print(f"[INFO] Follow the format in: {FORMAT_DOC_PATH}")
        return 0

    records = []
    with open(eval_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            obj = json.loads(stripped)
            if "relevant_role_ids" not in obj:
                print(f"[ERROR] Line {line_no} missing 'relevant_role_ids'")
                return 1
            records.append(obj)

    if not records:
        print("[INFO] Evaluation file is empty.")
        return 0

    results = {}
    for method in SUPPORTED_METHODS:
        ps, rs, ns, aps = [], [], [], []
        for rec in records:
            analysis = {
                "raw_text": rec.get("text", ""),
                "technical_skills": rec.get("technical_skills", []),
                "soft_skills": rec.get("soft_skills", []),
            }
            out = CareerRecommendationService.recommend(analysis, method=method, top_k=5)
            if method == "sbert" and out.get("requested_method_fallback"):
                results[method] = {"status": "skipped_sbert_model_not_loaded"}
                break
            ranked = [r["role_id"] for r in out["recommendations"]]
            relevant = set(rec["relevant_role_ids"])
            ps.append(precision_at_k(ranked, relevant, 5))
            rs.append(recall_at_k(ranked, relevant, 5))
            ns.append(ndcg_at_k(ranked, relevant, 5))
            aps.append(ap_at_k(ranked, relevant, 5))
        if method not in results and ps:
            n = float(len(ps))
            results[method] = {
                "precision_at_5": round(sum(ps) / n, 4),
                "recall_at_5": round(sum(rs) / n, 4),
                "ndcg_at_5": round(sum(ns) / n, 4),
                "map_at_5": round(sum(aps) / n, 4),
            }

    print(json.dumps({"dataset": eval_path, "num_resumes": len(records), "metrics": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
