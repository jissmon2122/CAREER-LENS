"""
Feature 3: SkillProof — AI Skill Verification Engine.

Exact 7 verification statuses:
  1. Resume Claimed
  2. Evidence Submitted
  3. Assessment Pending
  4. Verified
  5. Partially Verified
  6. Not Verified
  7. Verification Unavailable

Strict Honesty Rules:
- Never mark a skill as Verified without sufficient evidence (passing an internal SkillProof assessment).
- Never assume an external certificate proves practical proficiency.
- Never claim third-party issuer API verification when no authorized API is configured.
- Always explain WHY a skill holds its verification status.
- Aspirational ("want to learn") mentions are separated from claimed skills.
"""

import json
import os
import re
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from app.models.skill_proof import (
    CertificateSubmissionModel,
    SkillAssessmentAttemptModel,
    SkillVerificationModel,
)

STATUS_RESUME_CLAIMED = "Resume Claimed"
STATUS_EVIDENCE_SUBMITTED = "Evidence Submitted"
STATUS_ASSESSMENT_PENDING = "Assessment Pending"
STATUS_VERIFIED = "Verified"
STATUS_PARTIALLY_VERIFIED = "Partially Verified"
STATUS_NOT_VERIFIED = "Not Verified"
STATUS_VERIFICATION_UNAVAILABLE = "Verification Unavailable"

ALL_VERIFICATION_STATUSES = [
    STATUS_RESUME_CLAIMED,
    STATUS_EVIDENCE_SUBMITTED,
    STATUS_ASSESSMENT_PENDING,
    STATUS_VERIFIED,
    STATUS_PARTIALLY_VERIFIED,
    STATUS_NOT_VERIFIED,
    STATUS_VERIFICATION_UNAVAILABLE,
]

_KNOWN_ISSUERS = (
    "coursera", "udemy", "edx", "nptel", "swayam", "aws", "amazon web services",
    "microsoft", "google", "ibm", "meta", "oracle", "cisco", "python institute",
    "freecodecamp", "kaggle", "datacamp", "deeplearning.ai", "harvard", "stanford",
    "linkedin learning", "salesforce", "tableau", "linux foundation", "cncf", "comptia",
)

_SUSPICIOUS_TERMS = ("fake", "sample certificate", "template", "lorem ipsum", "test cert", "for demo only")

_LEVEL_RANK = {"beginner": 1, "intermediate": 2, "advanced": 3}

_BANK_CACHE = None


class SkillProofService:
    @classmethod
    def load_assessment_bank(cls) -> Dict[str, Any]:
        global _BANK_CACHE
        if _BANK_CACHE is None:
            bank_path = os.path.join(os.path.dirname(__file__), "..", "data", "skill_assessments_bank.json")
            with open(bank_path, "r", encoding="utf-8") as f:
                _BANK_CACHE = json.load(f)
        return _BANK_CACHE

    @classmethod
    def list_assessments(cls, user_id: str) -> Dict[str, Any]:
        bank = cls.load_assessment_bank().get("skills", {})
        attempts = SkillAssessmentAttemptModel.list_by_user(user_id, limit=100)
        best_map: Dict[str, Dict[str, Any]] = {}
        for a in attempts:
            key = (a.get("skill", "").lower(), a.get("level", "").lower())
            prev = best_map.get(key)
            if not prev or float(a.get("score_pct", 0)) > float(prev.get("score_pct", 0)):
                best_map[key] = a

        catalog = []
        for skill_name, levels in bank.items():
            level_rows = []
            for lvl in ("beginner", "intermediate", "advanced"):
                qs = levels.get(lvl, [])
                if not qs:
                    continue
                best = best_map.get((skill_name.lower(), lvl))
                level_rows.append({
                    "level": lvl,
                    "question_count": len(qs),
                    "best_score_pct": best.get("score_pct") if best else None,
                    "last_status": best.get("resulting_status") if best else None,
                    "attempted": best is not None,
                })
            catalog.append({"skill": skill_name, "levels": level_rows})

        return {
            "assessments": catalog,
            "recent_attempts": attempts[:15],
            "grading_note": (
                "Passing Intermediate or Advanced (>=75%) marks a skill as Verified; "
                "passing Beginner (>=75%) or scoring 60–74% marks it Partially Verified; "
                "scoring <60% marks it Not Verified. Retakes are allowed."
            ),
        }

    @classmethod
    def get_assessment_questions(cls, skill: str, level: str) -> Optional[Dict[str, Any]]:
        """Return questions WITHOUT leaking answer keys or explanations."""
        bank = cls.load_assessment_bank().get("skills", {})
        matched_skill = next((k for k in bank.keys() if k.lower() == (skill or "").strip().lower()), None)
        if not matched_skill:
            return None
        lvl = (level or "").strip().lower()
        qs = bank[matched_skill].get(lvl)
        if not qs:
            return None

        sanitized = [
            {
                "id": q["id"],
                "type": q.get("type", "mcq"),
                "question": q["question"],
                "options": q["options"],
            }
            for q in qs
        ]
        return {
            "skill": matched_skill,
            "level": lvl,
            "question_count": len(sanitized),
            "questions": sanitized,
        }

    @classmethod
    def grade_assessment(cls, user_id: str, skill: str, level: str, responses: Dict[str, str]) -> Optional[Dict[str, Any]]:
        bank = cls.load_assessment_bank().get("skills", {})
        matched_skill = next((k for k in bank.keys() if k.lower() == (skill or "").strip().lower()), None)
        if not matched_skill:
            return None
        lvl = (level or "").strip().lower()
        qs = bank[matched_skill].get(lvl)
        if not qs:
            return None

        correct_count = 0
        item_results = []
        for q in qs:
            submitted = str((responses or {}).get(q["id"], "")).strip()
            is_correct = submitted == q["answer"]
            if is_correct:
                correct_count += 1
            item_results.append({
                "id": q["id"],
                "question": q["question"],
                "submitted": submitted or None,
                "correct_answer": q["answer"],
                "is_correct": is_correct,
                "explanation": q.get("explanation", ""),
            })

        score_pct = round((correct_count / len(qs)) * 100.0, 1)

        if score_pct >= 75.0 and lvl in ("intermediate", "advanced"):
            resulting_status = STATUS_VERIFIED
            reason = f"Passed CareerLens {lvl.title()} assessment for {matched_skill} ({score_pct}%)."
        elif score_pct >= 75.0 and lvl == "beginner":
            resulting_status = STATUS_PARTIALLY_VERIFIED
            reason = (
                f"Passed CareerLens Beginner assessment for {matched_skill} ({score_pct}%). "
                "Pass Intermediate or Advanced (>=75%) to reach full Verified status."
            )
        elif score_pct >= 60.0:
            resulting_status = STATUS_PARTIALLY_VERIFIED
            reason = (
                f"Scored {score_pct}% on {lvl.title()} {matched_skill} assessment (60–74% band). "
                "Review explanations and retake to reach Verified (>=75%)."
            )
        else:
            resulting_status = STATUS_NOT_VERIFIED
            reason = f"Scored {score_pct}% on {lvl.title()} {matched_skill} assessment (<60% threshold)."

        attempt = SkillAssessmentAttemptModel.insert(user_id, {
            "skill": matched_skill,
            "skill_key": matched_skill.lower(),
            "level": lvl,
            "score_pct": score_pct,
            "correct_count": correct_count,
            "total_questions": len(qs),
            "resulting_status": resulting_status,
            "reason": reason,
        })

        # Persist verification status so Job Matching & Career Readiness read it immediately
        SkillVerificationModel.upsert_by_user_key(
            user_id,
            {"skill_key": matched_skill.lower()},
            {
                "skill": matched_skill,
                "skill_key": matched_skill.lower(),
                "status": resulting_status,
                "source": "careerlens_assessment",
                "level": lvl,
                "best_score_pct": score_pct,
                "reason": reason,
            },
        )

        # Invalidate cached job recommendations for this user so updated verified skills apply
        try:
            from app.routes.job import clear_recommendations_cache
            clear_recommendations_cache(user_id)
        except Exception:
            pass

        return {
            "attempt": attempt,
            "score_pct": score_pct,
            "correct_count": correct_count,
            "total_questions": len(qs),
            "resulting_status": resulting_status,
            "verification_reason": reason,
            "feedback": item_results,
            "disclaimer": "Internal CareerLens knowledge assessment — demonstrates concept proficiency on this quiz, not independent third-party licensing.",
        }

    @classmethod
    def _parse_date(cls, raw_val: str) -> Optional[date]:
        if not raw_val:
            return None
        s = str(raw_val).strip()
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%Y-%m"):
            try:
                return datetime.strptime(s[:10], fmt).date()
            except ValueError:
                continue
        return None

    @classmethod
    def evaluate_certificate(
        cls,
        user_id: str,
        title: str,
        issuer: str,
        skills: List[str],
        issue_date: str = "",
        expiry_date: str = "",
        credential_id: str = "",
        credential_url: str = "",
        extracted_text: str = "",
        filename: str = "",
    ) -> Dict[str, Any]:
        """
        Method A: External Certification Submission & Heuristic Integrity Check.
        NEVER falsely claims automated third-party issuer API verification or practical proficiency.
        """
        text_low = f"{title} {issuer} {extracted_text}".lower()
        clean_title = (title or "").strip()[:160]
        clean_issuer = (issuer or "").strip()[:120]
        clean_skills = [str(s).strip()[:60] for s in (skills or []) if str(s).strip()][:15]

        # Attempt heuristic extraction from uploaded document text if metadata fields blank
        if not clean_issuer and extracted_text:
            for known in _KNOWN_ISSUERS:
                if known in extracted_text.lower():
                    clean_issuer = known.title()
                    break
        if not clean_title and extracted_text:
            first_line = next((ln.strip() for ln in extracted_text.splitlines() if len(ln.strip()) >= 6), "")
            clean_title = first_line[:120]

        flags: List[str] = []
        today = date.today()
        exp_obj = cls._parse_date(expiry_date)
        iss_obj = cls._parse_date(issue_date)

        if any(term in text_low for term in _SUSPICIOUS_TERMS):
            flags.append("Document contains placeholder/suspicious marker text.")
        if not clean_issuer:
            flags.append("Issuing organization could not be identified.")
        if not clean_title or len(clean_title) < 4:
            flags.append("Certificate title is missing or too short.")
        if not clean_skills:
            flags.append("No associated technical skills were specified.")
        if iss_obj and iss_obj > today:
            flags.append(f"Issue date ({iss_obj.isoformat()}) is in the future.")
        if not credential_id and not credential_url:
            flags.append("No credential ID or issuer URL provided — authenticity cannot be checked externally.")
        if credential_url and not str(credential_url).strip().lower().startswith("https://"):
            flags.append("Credential URL does not use HTTPS.")

        is_expired = bool(exp_obj and exp_obj < today)
        if is_expired:
            flags.append(f"Certificate expired on {exp_obj.isoformat()}.")

        is_suspicious = any(
            ("placeholder" in f.lower() or "future" in f.lower()) for f in flags
        )
        missing_core_meta = (not clean_issuer or not clean_title or len(clean_title) < 4)

        if is_expired:
            cert_status = STATUS_NOT_VERIFIED
            reason = f"Certificate expired on {exp_obj.isoformat()} and cannot support active skill verification."
        elif is_suspicious:
            cert_status = STATUS_NOT_VERIFIED
            reason = "Certificate flagged as suspicious or inconsistent. Submit a genuine document or complete a CareerLens assessment."
        elif missing_core_meta:
            cert_status = STATUS_VERIFICATION_UNAVAILABLE
            reason = "Could not extract enough metadata (title/issuer) to evaluate this certificate."
        else:
            # Even with complete metadata, without an authorized issuer API we NEVER falsely mark it Verified as practical mastery!
            cert_status = STATUS_EVIDENCE_SUBMITTED
            reason = (
                "Certificate metadata recorded as submitted evidence. "
                "No authorized third-party issuer API check is available, and a certificate alone does not prove practical proficiency. "
                "Complete a CareerLens SkillProof assessment to reach Verified status."
            )

        saved = CertificateSubmissionModel.insert(user_id, {
            "title": clean_title,
            "issuer": clean_issuer,
            "skills": clean_skills,
            "issue_date": iss_obj.isoformat() if iss_obj else (issue_date or ""),
            "expiry_date": exp_obj.isoformat() if exp_obj else (expiry_date or ""),
            "credential_id": (credential_id or "").strip()[:100],
            "credential_url": (credential_url or "").strip()[:300],
            "filename": (filename or "").strip()[:160],
            "is_expired": is_expired,
            "is_suspicious": is_suspicious,
            "flags": flags,
            "issuer_api_verified": False,
            "verification_status": cert_status,
            "verification_reason": reason,
        })

        # Update per-skill verification only if user does not already hold Verified status
        for sk in clean_skills:
            sk_key = sk.lower()
            existing = SkillVerificationModel.list_by_user(user_id, limit=200)
            prev = next((e for e in existing if e.get("skill_key") == sk_key), None)
            if prev and prev.get("status") == STATUS_VERIFIED:
                continue
            SkillVerificationModel.upsert_by_user_key(
                user_id,
                {"skill_key": sk_key},
                {
                    "skill": sk,
                    "skill_key": sk_key,
                    "status": cert_status,
                    "source": "certificate_submission",
                    "reason": reason,
                },
            )

        return saved

    @classmethod
    def get_user_verified_skill_keys(cls, user_id: str) -> set:
        """Return set of lowercase skills that earned Verified or Partially Verified status."""
        records = SkillVerificationModel.list_by_user(user_id, limit=200)
        return {
            r.get("skill_key", "")
            for r in records
            if r.get("status") in (STATUS_VERIFIED, STATUS_PARTIALLY_VERIFIED) and r.get("skill_key")
        }

    @classmethod
    def get_user_full_verified_only_keys(cls, user_id: str) -> set:
        records = SkillVerificationModel.list_by_user(user_id, limit=200)
        return {
            r.get("skill_key", "")
            for r in records
            if r.get("status") == STATUS_VERIFIED and r.get("skill_key")
        }

    @classmethod
    def build_unified_status(cls, user_id: str, resume_analysis: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Combine resume evidence, aspirational exclusions, certs, and SkillProof assessments into the 7 statuses."""
        bank_skills_lower = {k.lower(): k for k in cls.load_assessment_bank().get("skills", {}).keys()}
        ver_records = {r.get("skill_key"): r for r in SkillVerificationModel.list_by_user(user_id, limit=200)}
        certs = CertificateSubmissionModel.list_by_user(user_id, limit=50)
        attempts = SkillAssessmentAttemptModel.list_by_user(user_id, limit=100)

        ev_map = {
            str(e.get("skill", "")).lower(): e
            for e in (resume_analysis or {}).get("skill_evidence") or []
            if e.get("kind") != "soft"
        }
        resume_skills = list((resume_analysis or {}).get("technical_skills") or [])
        aspirational = list((resume_analysis or {}).get("aspirational_mentions_excluded") or [])

        all_keys: Dict[str, str] = {}
        for sk in resume_skills:
            all_keys[sk.lower()] = sk
        for k, rec in ver_records.items():
            if k:
                all_keys.setdefault(k, rec.get("skill") or k)

        rows = []
        status_counts = {st: 0 for st in ALL_VERIFICATION_STATUSES}

        for sk_key in sorted(all_keys.keys()):
            label = all_keys[sk_key]
            ev = ev_map.get(sk_key)
            rec = ver_records.get(sk_key)
            strength = ev.get("evidence_strength") if ev else None
            has_assessment_bank = sk_key in bank_skills_lower
            skill_certs = [c for c in certs if any(str(s).lower() == sk_key for s in (c.get("skills") or []))]

            if rec and rec.get("status") in ALL_VERIFICATION_STATUSES:
                status = rec["status"]
                reason = rec.get("reason") or "Updated via SkillProof submission."
            elif strength == "certification" or skill_certs:
                status = STATUS_EVIDENCE_SUBMITTED
                reason = "Certification reference present; complete an internal assessment to verify practical knowledge."
            elif strength == "project_or_experience":
                status = STATUS_ASSESSMENT_PENDING if has_assessment_bank else STATUS_RESUME_CLAIMED
                reason = (
                    "Supported by project/experience text in resume. Take the SkillProof assessment to verify."
                    if has_assessment_bank
                    else "Supported by project/experience text in resume; no automated assessment bank exists yet for this skill."
                )
            else:
                status = STATUS_RESUME_CLAIMED
                reason = "Mentioned in resume without supporting project evidence, certificate, or passing assessment."

            status_counts[status] += 1
            rows.append({
                "skill": label,
                "status": status,
                "reason": reason,
                "evidence_strength": strength or "none_in_resume",
                "resume_evidence_sentence": (ev.get("evidence", [{}])[0].get("evidence_sentence", "") if ev and ev.get("evidence") else ""),
                "assessment_available": has_assessment_bank,
                "assessment_skill_name": bank_skills_lower.get(sk_key),
                "certificates_count": len(skill_certs),
                "best_assessment_score": rec.get("best_score_pct") if rec else None,
            })

        total = len(rows)
        verified_n = status_counts[STATUS_VERIFIED]
        partial_n = status_counts[STATUS_PARTIALLY_VERIFIED]

        return {
            "skills": rows,
            "summary": {
                "total_skills_tracked": total,
                "verified_count": verified_n,
                "partially_verified_count": partial_n,
                "verified_coverage_pct": round(((verified_n + 0.5 * partial_n) / total) * 100.0, 1) if total else 0.0,
                "by_status": status_counts,
                "certificates_submitted": len(certs),
                "assessments_completed": len(attempts),
            },
            "aspirational_mentions_excluded": aspirational,
            "allowed_statuses": ALL_VERIFICATION_STATUSES,
            "honesty_notice": (
                "CareerLens never treats a bare resume mention or an external certificate alone as proven practical proficiency. "
                "Third-party issuer API checks are not currently configured; external certificates are flagged clearly as Evidence Submitted, Not Verified, or Verification Unavailable."
            ),
        }
