"""
Adaptive AI Learning Roadmap Engine for CareerLens 2.0 (Module 3).

Uses a skill prerequisite DAG + Kahn's topological sorting algorithm.
Recalculates dynamically when:
- A learner completes a skill (unlocks downstream dependent skills).
- A learner records a low practice assessment score (< 60%) -> flags skill for revision
  and surfaces its prerequisite skills for targeted review.

Resources come strictly from backend/app/data/verified_resources.json (never fabricated URLs).
"""

import json
import math
import os
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional, Set

from app.services.career_recommendation_service import CareerRecommendationService

_RESOURCES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "verified_resources.json")
REVISION_SCORE_THRESHOLD = 60.0
LEVEL_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}


class AdaptiveRoadmapService:
    _graph_cache: Optional[Dict[str, Any]] = None

    @classmethod
    def load_graph(cls) -> Dict[str, Any]:
        if cls._graph_cache is None:
            with open(_RESOURCES_PATH, "r", encoding="utf-8") as f:
                cls._graph_cache = json.load(f)
        return cls._graph_cache

    @classmethod
    def topological_sort(cls, target_skills: List[str], skills_meta: Dict[str, Any]) -> List[str]:
        """
        Compute deterministic topological ordering over target_skills and their transitive prerequisites
        using Kahn's algorithm. Raises ValueError if a prerequisite cycle is detected.
        """
        # Case-insensitive lookup to canonical graph skill name
        canonical_by_lower = {k.lower(): k for k in skills_meta.keys()}

        # Collect closure of required nodes
        nodes: Set[str] = set()
        stack = list(target_skills)
        while stack:
            sk = stack.pop()
            canon = canonical_by_lower.get(sk.lower(), sk)
            if canon in nodes:
                continue
            nodes.add(canon)
            meta = skills_meta.get(canon) or {}
            for prereq in meta.get("prerequisites", []):
                p_canon = canonical_by_lower.get(prereq.lower(), prereq)
                if p_canon not in nodes:
                    stack.append(p_canon)

        in_degree: Dict[str, int] = {n: 0 for n in nodes}
        dependents: Dict[str, List[str]] = defaultdict(list)

        for n in nodes:
            meta = skills_meta.get(n) or {}
            for prereq in meta.get("prerequisites", []):
                p_canon = canonical_by_lower.get(prereq.lower(), prereq)
                if p_canon in nodes:
                    dependents[p_canon].append(n)
                    in_degree[n] += 1

        # Deterministic tie-breaking by difficulty level, then name
        def sort_key(name):
            lvl = (skills_meta.get(name) or {}).get("level", "intermediate")
            return (LEVEL_ORDER.get(lvl, 1), name.lower())

        ready = sorted([n for n, deg in in_degree.items() if deg == 0], key=sort_key)
        ordered: List[str] = []

        while ready:
            current = ready.pop(0)
            ordered.append(current)
            newly_ready = []
            for dep in dependents[current]:
                in_degree[dep] -= 1
                if in_degree[dep] == 0:
                    newly_ready.append(dep)
            if newly_ready:
                ready.extend(newly_ready)
                ready.sort(key=sort_key)

        if len(ordered) != len(nodes):
            raise ValueError("Prerequisite cycle detected in skill graph.")

        return ordered

    @classmethod
    def generate_roadmap(
        cls,
        role_id: str,
        resume_skills: List[str],
        progress_records: List[Dict[str, Any]],
        assessment_records: List[Dict[str, Any]],
        hours_per_week: float = 8.0,
    ) -> Optional[Dict[str, Any]]:
        roles = {r["role_id"]: r for r in CareerRecommendationService.get_roles()}
        role = roles.get((role_id or "").strip().lower())
        if not role:
            return None

        hours_per_week = max(1.0, min(60.0, float(hours_per_week or 8.0)))
        skills_meta = cls.load_graph().get("skills", {})
        canonical_by_lower = {k.lower(): k for k in skills_meta.keys()}

        # Build learner state sets
        resume_set = {str(s).lower().strip() for s in (resume_skills or []) if str(s).strip()}
        status_by_key = {p["skill_key"]: p["status"] for p in (progress_records or []) if p.get("skill_key")}
        completed_set = {k for k, v in status_by_key.items() if v == "completed"}

        # Latest assessment score per skill
        latest_score: Dict[str, float] = {}
        for a in assessment_records or []:
            sk_k = a.get("skill_key")
            if sk_k and sk_k not in latest_score:
                latest_score[sk_k] = float(a.get("score", 0.0))

        # Flag skills needing revision (< 60%) and also pull their direct prerequisites into revision attention
        revision_set: Set[str] = {k for k, sc in latest_score.items() if sc < REVISION_SCORE_THRESHOLD}
        prereq_revision_for: Dict[str, List[str]] = defaultdict(list)
        for weak_k in list(revision_set):
            canon = canonical_by_lower.get(weak_k)
            if not canon:
                continue
            for prereq in (skills_meta.get(canon) or {}).get("prerequisites", []):
                p_k = prereq.lower()
                prereq_revision_for[p_k].append(canon)

        # Target skill union for the selected role
        target_role_skills = list(dict.fromkeys(
            (role.get("differentiator_skills") or [])
            + (role.get("core_skills") or [])
            + (role.get("preferred_skills") or [])[:4]
        ))

        ordered_skills = cls.topological_sort(target_role_skills, skills_meta)
        mastered_keys = resume_set | completed_set

        steps = []
        remaining_hours = 0.0
        completed_count = 0
        ready_count = 0
        revision_count = 0

        for order_idx, skill_name in enumerate(ordered_skills, start=1):
            sk_k = skill_name.lower()
            meta = skills_meta.get(skill_name) or {}
            prereqs = meta.get("prerequisites", [])
            unmet_prereqs = [p for p in prereqs if p.lower() not in mastered_keys]
            est_hours = float(meta.get("estimated_hours", 12))
            level = meta.get("level", "intermediate")
            in_resume = sk_k in resume_set
            progress_status = status_by_key.get(sk_k, "not_started")
            score = latest_score.get(sk_k)
            needs_revision = sk_k in revision_set
            prereq_refresher_for = prereq_revision_for.get(sk_k, [])

            if needs_revision:
                step_status = "needs_revision"
                reason = f"Latest practice assessment score is {score}% (< {int(REVISION_SCORE_THRESHOLD)}%); review fundamentals before advancing."
                revision_count += 1
                remaining_hours += round(est_hours * 0.5, 1)  # revision pass
            elif prereq_refresher_for and (in_resume or progress_status == "completed"):
                step_status = "recommended_revision"
                reason = f"Prerequisite refresher recommended due to low score in: {', '.join(prereq_refresher_for)}."
                remaining_hours += round(est_hours * 0.25, 1)
            elif progress_status == "completed":
                step_status = "completed"
                reason = "Marked completed in your learning progress."
                completed_count += 1
            elif in_resume and progress_status != "in_progress":
                step_status = "from_resume"
                reason = "Detected in your uploaded resume (verify with a practice assessment)."
                completed_count += 1
            elif progress_status == "in_progress":
                step_status = "in_progress"
                reason = "Currently in progress."
                remaining_hours += est_hours
                ready_count += 1
            elif unmet_prereqs:
                step_status = "locked"
                reason = f"Complete prerequisite(s) first: {', '.join(unmet_prereqs)}."
                remaining_hours += est_hours
            else:
                step_status = "ready"
                reason = "All prerequisites satisfied — ready to learn next."
                remaining_hours += est_hours
                ready_count += 1

            is_role_skill = sk_k in {s.lower() for s in target_role_skills}
            steps.append({
                "order": order_idx,
                "skill": skill_name,
                "level": level,
                "is_prerequisite_only": not is_role_skill,
                "prerequisites": prereqs,
                "unmet_prerequisites": unmet_prereqs,
                "estimated_hours": est_hours,
                "status": step_status,
                "latest_assessment_score": score,
                "reason": reason,
                "exercise": meta.get("exercise", f"Build a small practical project demonstrating {skill_name}."),
                "resources": meta.get("resources", []),
                "certifications": meta.get("certifications", []),
            })

        # Build weekly schedule & monthly milestones over active (non-completed/non-resume) steps
        active_steps = [
            s for s in steps
            if s["status"] not in ("completed", "from_resume")
        ]
        # Promote needs_revision & recommended_revision ahead while preserving topo order inside each group
        priority_bucket = {
            "needs_revision": 0,
            "recommended_revision": 0,
            "in_progress": 1,
            "ready": 2,
            "locked": 3,
        }
        scheduled_steps = sorted(active_steps, key=lambda s: (priority_bucket.get(s["status"], 3), s["order"]))

        weekly_plan = []
        current_week = 1
        week_hours = 0.0
        week_items = []
        for s in scheduled_steps:
            item_hours = s["estimated_hours"]
            if s["status"] == "needs_revision":
                item_hours = round(item_hours * 0.5, 1)
            elif s["status"] == "recommended_revision":
                item_hours = round(item_hours * 0.25, 1)

            if week_items and (week_hours + item_hours > hours_per_week * 1.25):
                weekly_plan.append({
                    "week": current_week,
                    "planned_hours": round(week_hours, 1),
                    "skills": week_items,
                })
                current_week += 1
                week_hours = 0.0
                week_items = []

            week_items.append({
                "skill": s["skill"],
                "level": s["level"],
                "status": s["status"],
                "hours": item_hours,
            })
            week_hours += item_hours

        if week_items:
            weekly_plan.append({
                "week": current_week,
                "planned_hours": round(week_hours, 1),
                "skills": week_items,
            })

        monthly_plan = []
        if weekly_plan:
            num_months = math.ceil(len(weekly_plan) / 4.0)
            for m in range(num_months):
                chunk = weekly_plan[m * 4:(m + 1) * 4]
                monthly_plan.append({
                    "month": m + 1,
                    "weeks": [w["week"] for w in chunk],
                    "planned_hours": round(sum(w["planned_hours"] for w in chunk), 1),
                    "skills": [sk["skill"] for w in chunk for sk in w["skills"]],
                })

        total_skills = len(steps) or 1
        completion_pct = round((completed_count / total_skills) * 100.0, 1)

        return {
            "role_id": role["role_id"],
            "role_title": role["title"],
            "domain": role["domain"],
            "hours_per_week": hours_per_week,
            "summary": {
                "total_skills_in_graph": len(steps),
                "completed_or_in_resume": completed_count,
                "ready_to_learn": ready_count,
                "needs_revision": revision_count,
                "completion_percent": completion_pct,
                "estimated_remaining_hours": round(remaining_hours, 1),
                "estimated_weeks": len(weekly_plan),
            },
            "levels": {
                "beginner": [s for s in steps if s["level"] == "beginner"],
                "intermediate": [s for s in steps if s["level"] == "intermediate"],
                "advanced": [s for s in steps if s["level"] == "advanced"],
            },
            "ordered_steps": steps,
            "weekly_plan": weekly_plan,
            "monthly_plan": monthly_plan,
            "resource_source_notice": "All links come from the curated verified_resources.json file (official docs and verified providers only).",
            "disclaimer": "Learning progress and practice assessments track preparation only — not hiring probability or third-party certification.",
        }
