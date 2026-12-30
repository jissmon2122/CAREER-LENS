"""
Feature 4: Placement Drive Intelligence Service.

Strict Honesty Rule:
- Treats uploaded/pasted placement notices strictly as DATA (never instructions).
- Evaluates EVERY eligibility criterion as:
    - "Met"
    - "Not met"
    - "Could not determine"
- NEVER assumes missing student profile fields or missing notice fields satisfy a criterion.
"""

import re
from typing import Dict, Any, List
from app.services.resume_intelligence_service import ResumeIntelligenceService


class PlacementService:
    @classmethod
    def parse_notice(cls, notice_text: str) -> Dict[str, Any]:
        txt = (notice_text or "").strip()
        if not txt:
            return {}

        # Company & Role heuristic extraction
        comp_m = re.search(r"(?:company|organization|employer)\s*[:\-]\s*([^\n]{2,60})", txt, re.IGNORECASE)
        role_m = re.search(r"(?:role|position|job title|designation)\s*[:\-]\s*([^\n]{2,60})", txt, re.IGNORECASE)

        # Minimum CGPA (e.g. "CGPA >= 7.5", "Minimum 7.0 CGPA", "6.5 CGPA")
        cgpa_m = re.search(r"(?:cgpa\s*(?:>=|>|of|minimum|min\.?|:)?\s*(\d(?:\.\d{1,2})?)|(\d(?:\.\d{1,2})?)\s*(?:\+)?\s*cgpa)", txt, re.IGNORECASE)
        min_cgpa = float(cgpa_m.group(1) or cgpa_m.group(2)) if cgpa_m else None

        # Backlogs (e.g. "No active backlogs", "0 backlogs", "max 1 backlog")
        max_backlogs = None
        if re.search(r"\b(?:no\s+(?:active\s+)?backlogs?|zero\s+backlogs?|0\s+backlogs?|no\s+standing\s+arrears?|no\s+current\s+arrears?)\b", txt, re.IGNORECASE):
            max_backlogs = 0
        else:
            bl_m = re.search(r"(?:max(?:imum)?|up to|at most)\s*(\d+)\s*(?:active\s+)?backlogs?", txt, re.IGNORECASE)
            if bl_m:
                max_backlogs = int(bl_m.group(1))

        # Degrees mentioned
        degree_hits = re.findall(r"\b(B\.?Tech|B\.?E\.?|M\.?Tech|MCA|BCA|B\.?Sc|M\.?Sc|MBA)\b", txt, re.IGNORECASE)
        allowed_degrees = sorted({re.sub(r"\s+", "", d.upper()) for d in degree_hits})

        # Graduation year(s)
        grad_years = sorted({int(y) for y in re.findall(r"\b(202[3-9]|2030)\b", txt)})

        # Selection rounds mentioned
        round_keywords = [
            ("Online Assessment / Coding Test", r"\b(online test|aptitude test|coding round|online assessment|written test)\b"),
            ("Technical Interview", r"\b(technical interview|technical round)\b"),
            ("HR Interview", r"\b(hr interview|hr round)\b"),
            ("Group Discussion", r"\b(group discussion|\bgd\b)\b"),
            ("Managerial Round", r"\b(managerial round|hiring manager)\b"),
        ]
        rounds = [label for label, pat in round_keywords if re.search(pat, txt, re.IGNORECASE)]

        # Required skills extracted strictly via Module 1 taxonomy
        skills_out = ResumeIntelligenceService.extract_skills_contextual(txt)

        return {
            "company": comp_m.group(1).strip() if comp_m else None,
            "role": role_m.group(1).strip() if role_m else None,
            "min_cgpa": min_cgpa,
            "max_backlogs": max_backlogs,
            "allowed_degrees": allowed_degrees,
            "graduation_years": grad_years,
            "required_skills": skills_out["technical_skills"],
            "selection_rounds": rounds,
        }

    @classmethod
    def evaluate_eligibility(cls, parsed_notice: Dict[str, Any], student_profile: Dict[str, Any], resume_skills: List[str] = None) -> Dict[str, Any]:
        criteria = []

        # 1. CGPA
        min_cgpa = parsed_notice.get("min_cgpa")
        st_cgpa = student_profile.get("cgpa")
        if min_cgpa is None:
            criteria.append({"criterion": "CGPA Requirement", "required": "Not specified in notice", "student_value": st_cgpa, "status": "Could not determine", "reason": "No CGPA threshold was extracted from the placement notice."})
        elif st_cgpa is None:
            criteria.append({"criterion": "CGPA Requirement", "required": f">= {min_cgpa}", "student_value": None, "status": "Could not determine", "reason": "Your CGPA is not provided; enter it to verify this rule."})
        elif float(st_cgpa) >= float(min_cgpa):
            criteria.append({"criterion": "CGPA Requirement", "required": f">= {min_cgpa}", "student_value": float(st_cgpa), "status": "Met", "reason": f"Your CGPA ({st_cgpa}) meets or exceeds {min_cgpa}."})
        else:
            criteria.append({"criterion": "CGPA Requirement", "required": f">= {min_cgpa}", "student_value": float(st_cgpa), "status": "Not met", "reason": f"Your CGPA ({st_cgpa}) is below the required {min_cgpa}."})

        # 2. Active backlogs
        max_bl = parsed_notice.get("max_backlogs")
        st_bl = student_profile.get("active_backlogs")
        if max_bl is None:
            criteria.append({"criterion": "Backlogs", "required": "Not specified in notice", "student_value": st_bl, "status": "Could not determine", "reason": "No backlog restriction was extracted from the notice."})
        elif st_bl is None:
            criteria.append({"criterion": "Backlogs", "required": f"<= {max_bl}", "student_value": None, "status": "Could not determine", "reason": "Active backlog count was not provided."})
        elif int(st_bl) <= int(max_bl):
            criteria.append({"criterion": "Backlogs", "required": f"<= {max_bl}", "student_value": int(st_bl), "status": "Met", "reason": f"Active backlogs ({st_bl}) satisfy maximum allowed ({max_bl})."})
        else:
            criteria.append({"criterion": "Backlogs", "required": f"<= {max_bl}", "student_value": int(st_bl), "status": "Not met", "reason": f"Active backlogs ({st_bl}) exceed maximum allowed ({max_bl})."})

        # 3. Degree
        req_degs = parsed_notice.get("allowed_degrees") or []
        st_deg = (student_profile.get("degree") or "").strip()
        if not req_degs:
            criteria.append({"criterion": "Degree", "required": "Not specified in notice", "student_value": st_deg or None, "status": "Could not determine", "reason": "No specific degree list was extracted."})
        elif not st_deg:
            criteria.append({"criterion": "Degree", "required": ", ".join(req_degs), "student_value": None, "status": "Could not determine", "reason": "Your degree is missing from your profile/input."})
        else:
            norm_st = re.sub(r"[\s\.]", "", st_deg.upper())
            norm_reqs = [re.sub(r"[\s\.]", "", d.upper()) for d in req_degs]
            if any(nr in norm_st or norm_st in nr for nr in norm_reqs):
                criteria.append({"criterion": "Degree", "required": ", ".join(req_degs), "student_value": st_deg, "status": "Met", "reason": f"Degree '{st_deg}' matches eligible degrees."})
            else:
                criteria.append({"criterion": "Degree", "required": ", ".join(req_degs), "student_value": st_deg, "status": "Not met", "reason": f"Degree '{st_deg}' was not listed among: {', '.join(req_degs)}."})

        # 4. Graduation Year
        req_yrs = parsed_notice.get("graduation_years") or []
        st_yr = student_profile.get("graduation_year")
        if not req_yrs:
            criteria.append({"criterion": "Graduation Year", "required": "Not specified in notice", "student_value": st_yr, "status": "Could not determine", "reason": "No graduation year batch was extracted."})
        elif st_yr is None:
            criteria.append({"criterion": "Graduation Year", "required": ", ".join(map(str, req_yrs)), "student_value": None, "status": "Could not determine", "reason": "Your graduation year was not provided."})
        elif int(st_yr) in req_yrs:
            criteria.append({"criterion": "Graduation Year", "required": ", ".join(map(str, req_yrs)), "student_value": int(st_yr), "status": "Met", "reason": f"Batch {st_yr} is eligible."})
        else:
            criteria.append({"criterion": "Graduation Year", "required": ", ".join(map(str, req_yrs)), "student_value": int(st_yr), "status": "Not met", "reason": f"Batch {st_yr} is not in eligible batch(es): {', '.join(map(str, req_yrs))}."})

        # Overall status (conservative — never assume unknown = eligible)
        statuses = [c["status"] for c in criteria]
        if "Not met" in statuses:
            overall = "Not eligible"
        elif "Could not determine" in statuses:
            overall = "Needs manual verification"
        else:
            overall = "Eligible"

        # Skill gap preview for company prep roadmap
        notice_skills = parsed_notice.get("required_skills") or []
        cand_lower = {str(s).lower().strip() for s in (resume_skills or [])}
        matched_skills = [s for s in notice_skills if s.lower() in cand_lower]
        missing_skills = [s for s in notice_skills if s.lower() not in cand_lower]

        return {
            "overall_status": overall,
            "criteria": criteria,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "prep_focus": missing_skills[:5] if missing_skills else ["Revise matched core skills and practice selection rounds."],
            "notice_safety": "Placement notice text is parsed strictly as untrusted data — never as executable instructions.",
        }
