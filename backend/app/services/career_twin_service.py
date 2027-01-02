"""
Unified Career Intelligence Services:
- Module 7: Explainable AI Career Advisor & Employability Readiness Summary
- Feature 1: AI Career Twin (consented, continuously updated digital profile)
- Feature 2: Career What-If Simulator (counterfactual role/skill simulation)
- Feature 3: Skill Proof & Evidence Verification (honest evidence tiers)
"""

from typing import Dict, Any, List
from app.services.career_recommendation_service import CareerRecommendationService
from app.services.adaptive_roadmap_service import AdaptiveRoadmapService


class CareerTwinService:
    @classmethod
    def build_skill_proof_matrix(
        cls,
        resume_analysis: Dict[str, Any],
        progress_records: List[Dict[str, Any]],
        assessment_records: List[Dict[str, Any]],
        declared_skills: List[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Feature 3: Honestly distinguish skill evidence tiers.
        Never claims third-party verification where none exists.
        """
        proof: Dict[str, Dict[str, Any]] = {}

        def _ensure(skill_name: str):
            k = skill_name.strip().lower()
            if k not in proof:
                proof[k] = {
                    "skill": skill_name.strip(),
                    "evidence_tiers": [],
                    "highest_tier": "self_declared",
                    "supporting_details": [],
                    "externally_verified": False,
                }
            return proof[k]

        for sk in (declared_skills or []):
            if sk and str(sk).strip():
                entry = _ensure(str(sk))
                if "self_declared" not in entry["evidence_tiers"]:
                    entry["evidence_tiers"].append("self_declared")

        ev_by_skill = {
            str(item.get("skill", "")).lower(): item
            for item in (resume_analysis or {}).get("skill_evidence") or []
        }
        projects = (resume_analysis or {}).get("projects") or []
        certs = (resume_analysis or {}).get("certifications") or []

        for sk in (resume_analysis or {}).get("technical_skills") or []:
            entry = _ensure(str(sk))
            if "resume_supported" not in entry["evidence_tiers"]:
                entry["evidence_tiers"].append("resume_supported")
            ev = ev_by_skill.get(str(sk).lower())
            if ev and ev.get("evidence"):
                entry["supporting_details"].append(ev["evidence"][0].get("evidence_sentence", ""))

            # Check if skill appears inside a listed project (project_demonstrated)
            sk_low = str(sk).lower()
            if any(sk_low in str(p.get("description", "")).lower() for p in projects):
                if "project_demonstrated" not in entry["evidence_tiers"]:
                    entry["evidence_tiers"].append("project_demonstrated")

            # Mentioned alongside a certification string (self-reported in resume, NOT independently verified)
            if any(sk_low in str(c).lower() for c in certs):
                if "certification_listed_in_resume" not in entry["evidence_tiers"]:
                    entry["evidence_tiers"].append("certification_listed_in_resume")

        # Practice assessments (>= 60%) count as assessment_demonstrated (internal practice)
        for a in assessment_records or []:
            sk = a.get("skill")
            sc = float(a.get("score", 0))
            if sk and sc >= 60.0:
                entry = _ensure(sk)
                if "assessment_demonstrated" not in entry["evidence_tiers"]:
                    entry["evidence_tiers"].append("assessment_demonstrated")
                entry["supporting_details"].append(f"Internal practice assessment: {sc}%")

        for p in progress_records or []:
            if p.get("status") == "completed" and p.get("skill"):
                entry = _ensure(p["skill"])
                if "self_declared_completed" not in entry["evidence_tiers"]:
                    entry["evidence_tiers"].append("self_declared_completed")

        rank = {
            "self_declared": 0,
            "self_declared_completed": 1,
            "resume_supported": 2,
            "project_demonstrated": 3,
            "assessment_demonstrated": 4,
            "certification_listed_in_resume": 4,
        }
        result = []
        for entry in proof.values():
            if entry["evidence_tiers"]:
                entry["highest_tier"] = max(entry["evidence_tiers"], key=lambda t: rank.get(t, 0))
            entry["supporting_details"] = [d for d in entry["supporting_details"] if d][:2]
            result.append(entry)

        result.sort(key=lambda x: (-rank.get(x["highest_tier"], 0), x["skill"].lower()))
        return result

    @classmethod
    def simulate_what_if(
        cls,
        resume_analysis: Dict[str, Any],
        add_skills: List[str] = None,
        target_role_id: str = None,
    ) -> Dict[str, Any]:
        """Feature 2: Counterfactual What-If simulation without mutating real profile."""
        base_analysis = resume_analysis or {"raw_text": "", "technical_skills": [], "soft_skills": []}
        added_clean = [str(s).strip() for s in (add_skills or []) if str(s).strip()]

        sim_skills = list(dict.fromkeys(list(base_analysis.get("technical_skills") or []) + added_clean))
        sim_text = f"{base_analysis.get('raw_text', '')}\nSimulated additions: {' '.join(added_clean)}".strip()
        simulated_analysis = {**base_analysis, "technical_skills": sim_skills, "raw_text": sim_text}

        before_recs = CareerRecommendationService.recommend(base_analysis, method="hybrid", top_k=10)["recommendations"]
        after_recs = CareerRecommendationService.recommend(simulated_analysis, method="hybrid", top_k=10)["recommendations"]

        before_map = {r["role_id"]: r for r in before_recs}
        after_map = {r["role_id"]: r for r in after_recs}

        role_deltas = []
        for rid, after_r in after_map.items():
            before_r = before_map.get(rid, {"compatibility_score": 0.0, "missing_skills": []})
            delta = round(after_r["compatibility_score"] - before_r["compatibility_score"], 2)
            role_deltas.append({
                "role_id": rid,
                "title": after_r["title"],
                "before_score": before_r["compatibility_score"],
                "after_score": after_r["compatibility_score"],
                "score_delta": delta,
                "missing_skills_before": len(before_r.get("missing_skills", [])),
                "missing_skills_after": len(after_r.get("missing_skills", [])),
            })

        role_deltas.sort(key=lambda x: (-x["score_delta"], -x["after_score"]))
        focus_delta = next((d for d in role_deltas if d["role_id"] == target_role_id), role_deltas[0] if role_deltas else None)

        return {
            "simulated_added_skills": added_clean,
            "target_role_id": target_role_id,
            "focus_role_change": focus_delta,
            "all_role_changes": role_deltas[:5],
            "top_roles_before": [r["title"] for r in before_recs[:3]],
            "top_roles_after": [r["title"] for r in after_recs[:3]],
            "disclaimer": "Hypothetical counterfactual simulation — real resume and stored profile were NOT modified. Does not promise employment or salary outcomes.",
        }

    @classmethod
    def build_employability_summary(
        cls,
        resume_analysis: Dict[str, Any],
        progress_records: List[Dict[str, Any]],
        assessment_records: List[Dict[str, Any]],
        interview_answers: List[Dict[str, Any]],
        applications: List[Dict[str, Any]],
        target_role_id: str = "software_developer",
        skillproof_summary: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Module 7: Unified Explainable Employability Readiness Dashboard."""
        resume_score = float((resume_analysis or {}).get("resume_score") or 0.0)
        ats_score = float((resume_analysis or {}).get("ats_score") or 0.0)

        top_recs = CareerRecommendationService.recommend(
            resume_analysis or {"technical_skills": [], "raw_text": ""}, method="hybrid", top_k=5
        )["recommendations"]
        top_role = next((r for r in top_recs if r["role_id"] == target_role_id), top_recs[0] if top_recs else None)
        compat_score = float(top_role["compatibility_score"]) if top_role else 0.0

        roadmap = AdaptiveRoadmapService.generate_roadmap(
            role_id=target_role_id,
            resume_skills=(resume_analysis or {}).get("technical_skills") or [],
            progress_records=progress_records,
            assessment_records=assessment_records,
        )
        roadmap_pct = float(roadmap["summary"]["completion_percent"]) if roadmap else 0.0

        interview_scores = [float(a.get("overall_score", 0)) for a in (interview_answers or []) if a.get("overall_score") is not None]
        avg_interview = round(sum(interview_scores) / len(interview_scores), 1) if interview_scores else None

        verified_cov = float((skillproof_summary or {}).get("verified_coverage_pct", 0.0)) if skillproof_summary else None

        components = [
            {"component": "Resume Quality", "score": round(resume_score, 1), "explanation": "Deterministic score across contact, education, skills, projects, certifications, experience, and structure."},
            {"component": "ATS Compatibility", "score": round(ats_score, 1), "explanation": "Readability, standard headings, keyword coverage, and extractability."},
            {"component": "Career Compatibility", "score": round(compat_score, 1), "explanation": f"Hybrid alignment against '{top_role['title'] if top_role else target_role_id}'."},
            {"component": "Verified Skill Coverage (SkillProof)", "score": round(verified_cov, 1) if verified_cov is not None else None, "explanation": f"{(skillproof_summary or {}).get('verified_count', 0)} verified and {(skillproof_summary or {}).get('partially_verified_count', 0)} partially verified skill(s) via SkillProof assessments." if skillproof_summary else "Take SkillProof assessments to verify claimed skills."},
            {"component": "Roadmap Progress", "score": round(roadmap_pct, 1), "explanation": f"Prerequisite-sorted skills covered or completed for '{target_role_id}'."},
            {"component": "Interview Practice Avg", "score": avg_interview, "explanation": f"Average over {len(interview_scores)} practice answer(s) (rubric feedback only)." if interview_scores else "Complete a mock interview session to measure practice readiness."},
        ]

        available_scores = [c["score"] for c in components if c["score"] is not None]
        composite = round(sum(available_scores) / len(available_scores), 1) if available_scores else 0.0

        # Next best action explanation
        missing = (top_role or {}).get("recommended_skills") or []
        if not resume_analysis or not resume_analysis.get("technical_skills"):
            focus = "Upload and analyze a valid PDF or DOCX resume to unlock personalized career guidance."
        elif missing:
            focus = f"Prioritize learning '{missing[0]}' next — it is a high-weight missing skill for {top_role['title']}."
        elif not interview_scores:
            focus = "Start a Mock Interview session to practice explaining your projects clearly."
        else:
            focus = "Continue weekly adaptive roadmap milestones and track real applications."

        return {
            "composite_practice_readiness": composite,
            "components": components,
            "top_recommended_role": top_role["title"] if top_role else None,
            "recommended_next_focus": focus,
            "activity": {
                "completed_skills": sum(1 for p in (progress_records or []) if p.get("status") == "completed"),
                "assessments_logged": len(assessment_records or []),
                "interview_answers_logged": len(interview_answers or []),
                "applications_logged": len(applications or []),
            },
            "disclaimer": "This readiness indicator summarizes your preparation progress only — it is NOT a probability of getting hired.",
        }
