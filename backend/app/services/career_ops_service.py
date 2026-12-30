"""
CareerLens 2.0 Operational Intelligence Services:
- Feature 5: Job Application Analyzer (never guesses employer rejection reason)
- Feature 6: Adaptive Daily Career Missions (difficulty scales from performance + streaks)
- Feature 7: Skill Drift Detector (real historical observation delta only)
- Feature 9: Anonymous Peer Benchmarking (STRICTLY hides cohorts smaller than 10 users)
- Feature 10: Proactive Opportunity Agent (permitted providers only, source + date, never auto-applies)
- CareerLens AI Personal Career Mentor (strictly grounded in user's stored data; confirms before saving;
  clearly labelled deterministic fallback when no LLM API key is configured)
"""

import os
from collections import Counter
from datetime import datetime, timezone, date
from typing import Any, Dict, List

MIN_COHORT_SIZE = 10


class CareerOpsService:
    @staticmethod
    def analyze_applications(applications: List[Dict[str, Any]]) -> Dict[str, Any]:
        total = len(applications or [])
        stages = Counter((a.get("stage") or "applied").lower() for a in applications or [])
        outcomes = Counter((a.get("outcome") or "pending").lower() for a in applications or [])
        feedback_items = [a.get("employer_feedback", "").strip() for a in (applications or []) if (a.get("employer_feedback") or "").strip()]
        resume_versions = Counter((a.get("resume_version") or "unspecified") for a in applications or [])

        return {
            "total_applications": total,
            "by_stage": dict(stages),
            "by_outcome": dict(outcomes),
            "by_resume_version": dict(resume_versions),
            "recorded_employer_feedback_count": len(feedback_items),
            "recorded_feedback_samples": feedback_items[:5],
            "rejection_reason_notice": (
                "Only employer-provided feedback recorded by you is summarized. "
                "CareerLens never guesses or claims why an employer rejected an application without actual feedback."
            ),
        }

    @staticmethod
    def generate_daily_missions(target_skills: List[str], recent_assessments: List[Dict[str, Any]], completed_dates: List[str]) -> Dict[str, Any]:
        """Adaptive difficulty based on recent average assessment score."""
        scores = [float(a.get("score", 0)) for a in (recent_assessments or [])[:5]]
        avg = (sum(scores) / len(scores)) if scores else None
        if avg is not None and avg >= 80:
            difficulty = "intermediate"
        elif avg is not None and avg >= 60:
            difficulty = "standard"
        else:
            difficulty = "foundational"

        focus_skills = [s for s in (target_skills or ["SQL", "Python", "Git"])][:3]
        if not focus_skills:
            focus_skills = ["SQL", "Python", "Git"]

        today_str = date.today().isoformat()
        missions = [
            {
                "id": f"m_{today_str}_1",
                "title": f"Practice {focus_skills[0]} ({difficulty})",
                "description": (
                    f"Solve 3 {difficulty} exercises focused on {focus_skills[0]}."
                    if difficulty == "foundational" else f"Complete 5 {difficulty} problems using {focus_skills[0]}."
                ),
                "skill": focus_skills[0],
                "difficulty": difficulty,
                "estimated_minutes": 25 if difficulty == "foundational" else 40,
            },
            {
                "id": f"m_{today_str}_2",
                "title": "Project Explanation Drill",
                "description": "Write a 120-word STAR summary explaining one project's problem, architecture, and verified outcome.",
                "skill": "Communication",
                "difficulty": difficulty,
                "estimated_minutes": 15,
            },
        ]
        if len(focus_skills) > 1:
            missions.append({
                "id": f"m_{today_str}_3",
                "title": f"Mini Build Task: {focus_skills[1]}",
                "description": f"Draft or refine a small snippet/query demonstrating {focus_skills[1]} and log a self-check quiz score.",
                "skill": focus_skills[1],
                "difficulty": difficulty,
                "estimated_minutes": 30,
            })

        # Calculate simple consecutive day streak ending today or yesterday
        unique_days = sorted({d[:10] for d in (completed_dates or []) if d}, reverse=True)
        streak = 0
        cursor = date.today()
        for d_str in unique_days:
            try:
                d_obj = date.fromisoformat(d_str)
            except ValueError:
                continue
            delta = (cursor - d_obj).days
            if delta == 0 or delta == 1:
                streak += 1
                cursor = d_obj
            else:
                break

        return {
            "date": today_str,
            "difficulty": difficulty,
            "difficulty_reason": (
                f"Adjusted from recent average assessment score ({avg:.1f}%)."
                if avg is not None else "No practice assessments logged yet; starting at foundational level."
            ),
            "streak_days": streak,
            "missions": missions,
        }

    @staticmethod
    def compute_skill_drift(jobs: List[Dict[str, Any]], user_skills: List[str] = None) -> Dict[str, Any]:
        """Feature 7: Compare skill mention shares between earliest & latest halves of real posted jobs."""
        from app.services.forecasting.preprocessing import PreprocessingService

        dated = []
        for j in jobs or []:
            raw_d = j.get("posted_at") or j.get("posted_date") or j.get("first_seen_at")
            p = PreprocessingService.parse_period(raw_d, strict=True)
            if p:
                dated.append((p, j))

        months = sorted({p for p, _ in dated})
        if len(months) < 4:
            return {
                "status": "INSUFFICIENT_DATA",
                "message": f"Only {len(months)} distinct month(s) available; at least 4 distinct months are required to measure skill drift.",
                "growing": [],
                "declining": [],
                "roadmap_alerts": [],
            }

        mid = len(months) // 2
        early_months = set(months[:mid])
        recent_months = set(months[mid:])

        early_total = recent_total = 0
        early_counts, recent_counts = Counter(), Counter()
        for p, j in dated:
            sks = j.get("required_skills") or j.get("skills") or []
            if isinstance(sks, str):
                sks = [x.strip() for x in sks.split("|") if x.strip()]
            normed = {PreprocessingService.normalize_skill(str(s)) for s in sks if str(s).strip()}
            if p in early_months:
                early_total += 1
                early_counts.update(normed)
            elif p in recent_months:
                recent_total += 1
                recent_counts.update(normed)

        if early_total < 10 or recent_total < 10:
            return {
                "status": "INSUFFICIENT_DATA",
                "message": "Not enough jobs in early/recent windows (minimum 10 each) to estimate reliable skill drift.",
                "growing": [],
                "declining": [],
                "roadmap_alerts": [],
            }

        all_skills = set(early_counts.keys()) | set(recent_counts.keys())
        deltas = []
        for sk in all_skills:
            if early_counts[sk] + recent_counts[sk] < 5:
                continue
            early_rate = (early_counts[sk] / early_total) * 100.0
            recent_rate = (recent_counts[sk] / recent_total) * 100.0
            diff = round(recent_rate - early_rate, 2)
            deltas.append({
                "skill": sk,
                "early_share_pct": round(early_rate, 2),
                "recent_share_pct": round(recent_rate, 2),
                "delta_pct_points": diff,
                "early_jobs": early_counts[sk],
                "recent_jobs": recent_counts[sk],
            })

        growing = sorted([d for d in deltas if d["delta_pct_points"] > 0.5], key=lambda x: -x["delta_pct_points"])[:10]
        declining = sorted([d for d in deltas if d["delta_pct_points"] < -0.5], key=lambda x: x["delta_pct_points"])[:10]

        user_low = {str(s).lower().strip() for s in (user_skills or [])}
        alerts = [
            f"'{d['skill']}' grew by +{d['delta_pct_points']} pp in recent postings and is not currently in your resume skills."
            for d in growing[:5]
            if d["skill"] not in user_low
        ]

        return {
            "status": "OK",
            "early_window": [months[0], months[mid - 1]],
            "recent_window": [months[mid], months[-1]],
            "early_job_count": early_total,
            "recent_job_count": recent_total,
            "sampling_skew_warning": "Observed drift reflects collected postings in MongoDB and may be influenced by ingestion timing (see docs/FORECAST_DATASET_AUDIT.md).",
            "growing": growing,
            "declining": declining,
            "roadmap_alerts": alerts,
        }

    @staticmethod
    def compute_peer_benchmark(cohort_scores: List[float], user_score: float, cohort_label: str) -> Dict[str, Any]:
        """Feature 9: STRICTLY hides cohorts smaller than 10 users to protect privacy."""
        n = len(cohort_scores or [])
        if n < MIN_COHORT_SIZE:
            return {
                "cohort_label": cohort_label,
                "hidden": True,
                "cohort_size": n,
                "min_cohort_size": MIN_COHORT_SIZE,
                "message": f"Peer benchmarking is hidden because fewer than {MIN_COHORT_SIZE} users exist in this cohort (currently {n}).",
            }
        sorted_scores = sorted(cohort_scores)
        below_or_eq = sum(1 for s in sorted_scores if s <= user_score)
        percentile = round((below_or_eq / n) * 100.0, 1)
        mean_val = round(sum(sorted_scores) / n, 1)
        median_val = round(sorted_scores[n // 2], 1)
        return {
            "cohort_label": cohort_label,
            "hidden": False,
            "cohort_size": n,
            "min_cohort_size": MIN_COHORT_SIZE,
            "your_score": round(float(user_score), 1),
            "cohort_mean": mean_val,
            "cohort_median": median_val,
            "percentile": percentile,
            "privacy_notice": "Anonymous aggregated statistics only; no individual user records are exposed.",
        }

    @staticmethod
    def build_mentor_response(message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        CareerLens AI Personal Career Mentor (strictly grounded in stored user data).
        Uses clearly labelled deterministic tool-grounded fallback when no LLM API key is configured.
        Never mutates profile without explicit user confirmation (returns pending_confirmation if requested).
        """
        msg = (message or "").strip()
        low = msg.lower()
        llm_ready = bool(os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY"))

        skills = context.get("resume_skills") or []
        top_recs = context.get("top_roles") or []
        roadmap_summary = context.get("roadmap_summary") or {}
        interview_avg = context.get("interview_avg")
        apps_count = context.get("applications_count", 0)
        pending_confirmation = None

        # Detect profile-change intent -> ALWAYS require explicit confirmation before saving
        if any(p in low for p in ("change my target role", "update my role", "set my role", "save ", "add skill")):
            pending_confirmation = {
                "action": "profile_update_confirmation_required",
                "message": "I will not modify your stored profile or Career Twin automatically. Please use the dedicated profile/roadmap controls or confirm the exact change explicitly.",
            }

        if any(w in low for w in ("career", "role", "suit", "recommend", "why")):
            if top_recs:
                r0 = top_recs[0]
                reply = (
                    f"Based on your stored resume analysis, your top aligned role is **{r0['title']}** "
                    f"({r0['compatibility_score']}% alignment). Matched skills: {', '.join(r0.get('matched_skills', [])[:5]) or 'none yet'}. "
                    f"Next missing skills to focus on: {', '.join(r0.get('recommended_skills', [])[:3]) or 'none listed'}."
                )
            else:
                reply = "I don't see an analyzed resume in your account yet. Upload a PDF or DOCX resume so I can rank suitable career roles from your actual profile."
        elif any(w in low for w in ("missing", "gap", "learn next", "roadmap")):
            if top_recs:
                r0 = top_recs[0]
                reply = (
                    f"For **{r0['title']}**, your highest-priority missing skills are: "
                    f"{', '.join(r0.get('recommended_skills', [])[:4]) or 'none listed'}. "
                    f"Your current adaptive roadmap completion is {roadmap_summary.get('completion_percent', 0)}% "
                    f"({roadmap_summary.get('estimated_remaining_hours', 0)}h remaining)."
                )
            else:
                reply = "Upload and analyze a resume first so I can compute your real missing skills and prerequisite-sorted roadmap."
        elif "interview" in low:
            if interview_avg is not None:
                reply = f"Your average mock interview practice score across saved answers is **{interview_avg}%** (practice feedback only, not hiring probability). Focus on concrete STAR examples and technical concept coverage."
            else:
                reply = "You haven't logged any mock interview practice answers yet. Open the Mock Interview page to practice role-specific technical and HR questions."
        elif "sql" in low and "question" in low:
            reply = (
                "Here are 3 SQL practice questions:\n"
                "1. Difference between INNER JOIN, LEFT JOIN, and FULL OUTER JOIN.\n"
                "2. Find the second-highest salary per department using a window function (DENSE_RANK).\n"
                "3. Identify duplicate user emails using GROUP BY and HAVING."
            )
        elif any(w in low for w in ("progress", "twin", "application", "summary")):
            reply = (
                f"From your stored account data: {len(skills)} resume-extracted skill(s), "
                f"{apps_count} tracked job application(s), "
                f"roadmap completion {roadmap_summary.get('completion_percent', 0)}%"
                + (f", mock interview practice avg {interview_avg}%." if interview_avg is not None else ", no mock interviews logged yet.")
            )
        else:
            reply = (
                f"I'm grounded in your stored CareerLens profile ({len(skills)} skill(s) on file). "
                "Ask me about: which career suits your profile, missing skills, roadmap progress, mock interview feedback, SQL practice questions, or your application summary."
            )

        return {
            "reply": reply,
            "mode": "limited_deterministic_fallback",
            "mode_notice": (
                "No LLM API key is configured; responses come from a limited deterministic assistant reading your stored CareerLens data."
                if not llm_ready
                else "External LLM key detected, but live LLM generation is not yet enabled in this deployment; using the deterministic profile-grounded assistant."
            ),
            "pending_confirmation": pending_confirmation,
            "ai_generated_label": True,
            "grounded_data_summary": {
                "resume_skills_count": len(skills),
                "top_role": top_recs[0]["title"] if top_recs else None,
                "applications_count": apps_count,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
