"""
Read-only audit of real job-posting historical data for Module 4 (Skill Demand Forecasting).
Reports exact date range, unparseable/missing dates, monthly gaps, and monthly point counts
per skill and per city. NEVER modifies any database collection.
"""

import csv
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app.db import Database
from app.config import Config
from app.services.forecasting.preprocessing import PreprocessingService


def parse_strict_period(date_val):
    """Parse YYYY-MM strictly without ObjectId or hardcoded fallback."""
    if not date_val:
        return None
    if isinstance(date_val, (int, float)):
        try:
            num = float(date_val)
            if num > 1e11:
                num /= 1000.0
            if 1e8 < num < 2.5e9:
                return datetime.fromtimestamp(num, tz=timezone.utc).strftime("%Y-%m")
        except Exception:
            return None
    s = str(date_val).strip()
    if s.isdigit():
        try:
            num = float(s)
            if num > 1e11:
                num /= 1000.0
            if 1e8 < num < 2.5e9:
                return datetime.fromtimestamp(num, tz=timezone.utc).strftime("%Y-%m")
        except Exception:
            return None
    if len(s) >= 7 and s[:4].isdigit() and s[4] == "-" and s[5:7].isdigit():
        yr, mo = int(s[:4]), int(s[5:7])
        if 2000 <= yr <= 2035 and 1 <= mo <= 12:
            return f"{yr:04d}-{mo:02d}"
    return None


def month_range(start_ym, end_ym):
    sy, sm = map(int, start_ym.split("-"))
    ey, em = map(int, end_ym.split("-"))
    out = []
    cy, cm = sy, sm
    while (cy < ey) or (cy == ey and cm <= em):
        out.append(f"{cy:04d}-{cm:02d}")
        cm += 1
        if cm > 12:
            cm = 1
            cy += 1
    return out


def analyze_records(records, label):
    total = len(records)
    missing_dates = 0
    month_counts = Counter()
    skill_months = defaultdict(set)
    city_months = defaultdict(set)
    city_counts = Counter()

    for j in records:
        raw_date = j.get("posted_at") or j.get("posted_date") or j.get("first_seen_at")
        p = parse_strict_period(raw_date)
        if not p:
            missing_dates += 1
            continue
        month_counts[p] += 1

        loc = str(j.get("location") or j.get("display_location") or "").strip().lower()
        city_label = "other"
        for c in ("chennai", "bengaluru", "bangalore", "hyderabad", "mumbai", "pune", "delhi", "noida", "remote"):
            if c in loc:
                city_label = "bengaluru" if c == "bangalore" else c
                break
        city_months[city_label].add(p)
        city_counts[city_label] += 1

        raw_skills = j.get("required_skills") or j.get("skills") or []
        if isinstance(raw_skills, str):
            raw_skills = [x.strip() for x in raw_skills.split("|") if x.strip()]
        for sk in raw_skills:
            norm = PreprocessingService.normalize_skill(str(sk))
            if norm:
                skill_months[norm].add(p)

    sorted_months = sorted(month_counts.keys())
    gaps = []
    if len(sorted_months) >= 2:
        full = month_range(sorted_months[0], sorted_months[-1])
        gaps = [m for m in full if m not in month_counts]

    top_skills = sorted(
        [(sk, len(ms)) for sk, ms in skill_months.items()],
        key=lambda x: x[1],
        reverse=True,
    )[:20]

    max_months = max((len(ms) for ms in skill_months.values()), default=0)
    return {
        "source": label,
        "total_records": total,
        "records_with_valid_date": total - missing_dates,
        "records_missing_or_unparseable_date": missing_dates,
        "date_range": [sorted_months[0], sorted_months[-1]] if sorted_months else None,
        "distinct_months_observed": len(sorted_months),
        "missing_months_in_span": gaps,
        "monthly_job_counts": dict(sorted(month_counts.items())),
        "cities_total_jobs": dict(city_counts.most_common()),
        "cities_distinct_months": {c: len(ms) for c, ms in sorted(city_months.items(), key=lambda x: len(x[1]), reverse=True)},
        "unique_skills": len(skill_months),
        "top_skills_by_observed_months": [{"skill": s, "observed_months": c} for s, c in top_skills],
        "supports_seasonal_2_cycles_24m": len(sorted_months) >= 24 and not gaps,
        "max_observed_months_any_skill": max_months,
        "lstm_gru_justified": max_months >= 36 and len(gaps) == 0,
    }


def main():
    report = {}
    # 1. Read-only MongoDB query
    try:
        Database.initialize()
        coll = Database.get_db()["jobs"] if Database.is_connected() else None
        if coll is not None:
            docs = list(coll.find({}, {
                "posted_at": 1, "posted_date": 1, "first_seen_at": 1,
                "location": 1, "display_location": 1,
                "required_skills": 1, "skills": 1,
            }))
            report["mongodb_jobs"] = analyze_records(docs, "MongoDB Atlas jobs collection (read-only)")
        else:
            report["mongodb_jobs"] = {"error": "MongoDB not connected"}
    except Exception as exc:
        report["mongodb_jobs"] = {"error": str(exc)}

    # 2. Synthetic CSV (explicitly labelled)
    csv_path = os.path.join(BACKEND_ROOT, "datasets", "raw", "sample_jobs.csv")
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        report["sample_jobs_csv_synthetic"] = analyze_records(rows, "sample_jobs.csv (SYNTHETIC benchmark, 30 rows)")

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
