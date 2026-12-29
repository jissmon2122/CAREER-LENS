"""
Evaluation script comparing CareerLens Phase I regex baseline vs Module 1 contextual extractor.
Reports micro/macro Precision, Recall, F1, and elapsed time (ms) on a HUMAN-LABELLED JSONL test set.

Honesty rule: NEVER generates or fabricates labels. If the test set file does not exist,
prints the required labelling format path and exits cleanly.
"""

import json
import os
import sys
import time
from typing import Set, Tuple

# Ensure backend root is importable
BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app.services.extraction_service import ExtractionService
from app.services.resume_intelligence_service import ResumeIntelligenceService

DEFAULT_EVAL_PATH = os.path.join(BACKEND_ROOT, "datasets", "eval", "resume_skills_labelled.jsonl")
FORMAT_DOC_PATH = os.path.join(BACKEND_ROOT, "datasets", "resume_eval_format.md")


def prf(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return precision, recall, f1


def evaluate_method(records, extract_fn):
    total_tp = total_fp = total_fn = 0
    macro_p = macro_r = macro_f1 = 0.0
    t0 = time.perf_counter()

    for rec in records:
        expected: Set[str] = {s.strip().lower() for s in rec.get("expected_technical_skills", []) if s.strip()}
        predicted: Set[str] = {s.strip().lower() for s in extract_fn(rec.get("text", ""))}

        tp = len(expected & predicted)
        fp = len(predicted - expected)
        fn = len(expected - predicted)

        total_tp += tp
        total_fp += fp
        total_fn += fn

        p, r, f = prf(tp, fp, fn)
        macro_p += p
        macro_r += r
        macro_f1 += f

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    n = max(1, len(records))
    micro_p, micro_r, micro_f1 = prf(total_tp, total_fp, total_fn)

    return {
        "micro_precision": round(micro_p, 4),
        "micro_recall": round(micro_r, 4),
        "micro_f1": round(micro_f1, 4),
        "macro_precision": round(macro_p / n, 4),
        "macro_recall": round(macro_r / n, 4),
        "macro_f1": round(macro_f1 / n, 4),
        "total_tp": total_tp,
        "total_fp": total_fp,
        "total_fn": total_fn,
        "elapsed_ms": round(elapsed_ms, 2),
        "avg_ms_per_resume": round(elapsed_ms / n, 2),
    }


def main():
    eval_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EVAL_PATH
    if not os.path.exists(eval_path):
        print(f"[INFO] Hand-labelled test set not found at: {eval_path}")
        print(f"[INFO] No synthetic labels were generated.")
        print(f"[INFO] Please create a human-labelled JSONL file following: {FORMAT_DOC_PATH}")
        return 0

    records = []
    with open(eval_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped)
                if "text" not in obj or "expected_technical_skills" not in obj:
                    raise ValueError("Missing required keys 'text' or 'expected_technical_skills'")
                records.append(obj)
            except Exception as exc:
                print(f"[ERROR] Invalid JSONL at line {line_no}: {exc}")
                return 1

    if not records:
        print("[INFO] Evaluation file is empty. Add hand-labelled records and re-run.")
        return 0

    baseline_res = evaluate_method(
        records, lambda txt: ExtractionService.extract_skills(txt).get("technical_skills", [])
    )
    contextual_res = evaluate_method(
        records, lambda txt: ResumeIntelligenceService.extract_skills_contextual(txt).get("technical_skills", [])
    )

    print(json.dumps({
        "dataset": eval_path,
        "num_resumes": len(records),
        "baseline_regex": baseline_res,
        "contextual_taxonomy": contextual_res,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
