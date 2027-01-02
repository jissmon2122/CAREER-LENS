"""
Isolated Unit & API Integration Tests for CareerLens SkillProof & Phase II Enhancements:
- All 5 misleading-claim resume scenarios explicitly requested:
  1. Bare resume claim ("Skills: Python") -> Resume Claimed (NOT Verified)
  2. Aspirational mention ("I want to learn Python") -> excluded from technical_skills
  3. Project-backed Python mention -> evidence_strength=project_or_experience, Assessment Pending
  4. External certificate submission (valid -> Evidence Submitted; expired -> Not Verified;
     suspicious -> Not Verified; missing metadata -> Verification Unavailable)
  5. CareerLens internal Python assessment (no leaked answers; <60% Not Verified;
     Beginner 100% Partially Verified; Intermediate 100% Verified) + interconnection into
     Job Matching & Employability Readiness!
- Feature 4: ATS Resume vs. pasted Job Description
- Features 6 & 7: Portfolio Projects & Free vs Paid Verified Resources
- Feature 2: Mock Interview difficulty, mixed mode, and follow-up question
- Feature 10: Centralized Progress Tracker overview

Strictly isolated: zero writes to live MongoDB Atlas.
"""

import datetime
import unittest
from unittest.mock import patch

import jwt
from bson import ObjectId

from app import create_app
from app.config import Config
from app.models.learning_progress import AssessmentModel, LearningProgressModel
from app.models.phase2_collections import ApplicationModel, InterviewAnswerModel, InterviewSessionModel
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.skill_proof import (
    CertificateSubmissionModel,
    SkillAssessmentAttemptModel,
    SkillVerificationModel,
)
from app.routes.auth import _AUTH_USER_CACHE
from app.services.job_matching import JobMatchingEngine
from app.services.resume_intelligence_service import ResumeIntelligenceService
from app.services.skill_proof_service import SkillProofService


def _make_token(uid, email):
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode(
        {"sub": str(uid), "email": email, "name": "Test", "role": "student", "iat": now, "exp": now + datetime.timedelta(hours=1)},
        Config.JWT_SECRET_KEY,
        algorithm="HS256",
    )


class TestSkillProofAndEnhancements(unittest.TestCase):
    def setUp(self):
        for cls in (
            SkillVerificationModel,
            CertificateSubmissionModel,
            SkillAssessmentAttemptModel,
            InterviewSessionModel,
            InterviewAnswerModel,
            ApplicationModel,
        ):
            cls._mem = []
        LearningProgressModel._in_memory_store = {}
        AssessmentModel._in_memory_store = []
        _AUTH_USER_CACHE.clear()

        self.uid = str(ObjectId())
        self.uid_b = str(ObjectId())
        self.user_a = {"_id": self.uid, "email": "alice@test.local", "full_name": "Alice", "role": "student"}
        self.user_b = {"_id": self.uid_b, "email": "bob@test.local", "full_name": "Bob", "role": "student"}

        self.active_analysis = {
            "_id": ObjectId(),
            "resume_id": str(ObjectId()),
            "user_id": self.uid,
            "validation_status": "VALID_RESUME",
            "raw_text": (
                "Skills\nPython, SQL\n"
                "Summary\nI want to learn Kubernetes and interested in learning Terraform.\n"
                "Projects\nBuilt a SQL analytics query layer over 50k rows.\n"
            ),
            "technical_skills": ["Python", "SQL"],
            "soft_skills": ["Communication"],
            "skill_evidence": [
                {
                    "skill": "Python",
                    "kind": "technical",
                    "evidence_strength": "resume_claimed",
                    "evidence": [{"evidence_sentence": "Python, SQL"}],
                },
                {
                    "skill": "SQL",
                    "kind": "technical",
                    "evidence_strength": "project_or_experience",
                    "evidence": [{"evidence_sentence": "Built a SQL analytics query layer over 50k rows."}],
                },
            ],
            "aspirational_mentions_excluded": [
                {"skill": "Kubernetes", "evidence": "I want to learn Kubernetes."},
                {"skill": "Terraform", "evidence": "interested in learning Terraform."},
            ],
            "resume_score": 74,
            "ats_score": 80,
            "missing_sections": [{"section": "certifications", "severity": "LOW", "reason": "Optional."}],
            "weak_descriptions": [],
            "projects": [{"title": "SQL Analytics Layer", "description": "Built SQL queries over 50k rows."}],
        }

        self.patches = [
            patch("app.db.Database.initialize", return_value=None),
            patch("app.db.Database.get_db", return_value=None),
            patch("app.db.Database.is_connected", return_value=True),
            patch("app.models.phase2_collections.get_collection", return_value=None),
            patch("app.models.learning_progress.get_collection", return_value=None),
            patch("app.models.user.UserModel.find_by_id", side_effect=lambda u: self.user_a if str(u) == self.uid else (self.user_b if str(u) == self.uid_b else None)),
            patch.object(ResumeModel, "find_by_user", side_effect=lambda u: [{"_id": self.active_analysis["resume_id"]}] if str(u) == self.uid else []),
            patch.object(ResumeAnalysisModel, "find_by_resume_id", return_value=self.active_analysis),
        ]
        for p in self.patches:
            p.start()

        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        self.headers_a = {"Authorization": f"Bearer {_make_token(self.uid, 'alice@test.local')}"}
        self.headers_b = {"Authorization": f"Bearer {_make_token(self.uid_b, 'bob@test.local')}"}

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_01_misleading_resume_claims_distinguished(self):
        # 1) Bare mention vs 2) "want to learn" vs 3) project-backed mention
        text = (
            "Skills\n"
            "Java\n"
            "Summary\n"
            "I want to learn Python and I am planning to study Docker.\n"
            "Projects\n"
            "Implemented a REST service using SQL and Flask achieving 20% faster queries.\n"
        )
        out = ResumeIntelligenceService.extract_skills_contextual(text)
        self.assertIn("Java", out["technical_skills"])
        self.assertIn("SQL", out["technical_skills"])
        self.assertIn("Flask", out["technical_skills"])
        # Aspirational mentions MUST NOT be counted as possessed skills
        self.assertNotIn("Python", out["technical_skills"])
        self.assertNotIn("Docker", out["technical_skills"])
        asp_skills = {m["skill"] for m in out["aspirational_mentions_excluded"]}
        self.assertIn("Python", asp_skills)
        self.assertIn("Docker", asp_skills)

        ev_map = {e["skill"]: e["evidence_strength"] for e in out["skill_evidence"]}
        self.assertEqual(ev_map["Java"], "resume_claimed")
        self.assertEqual(ev_map["SQL"], "project_or_experience")

    def test_02_skillproof_status_matrix_and_certificates(self):
        st = self.client.get("/api/skillproof/status", headers=self.headers_a).get_json()["data"]
        smap = {s["skill"]: s["status"] for s in st["skills"]}
        self.assertEqual(smap["Python"], "Resume Claimed")
        self.assertEqual(smap["SQL"], "Assessment Pending")

        # Valid cert (future expiry) -> Evidence Submitted (NEVER falsely Verified!)
        c_ok = self.client.post(
            "/api/skillproof/certificates",
            json={
                "title": "PCEP Python Certification",
                "issuer": "Python Institute",
                "skills": ["Python"],
                "issue_date": "2025-06-01",
                "expiry_date": "2029-06-01",
                "credential_id": "CRED-123",
                "credential_url": "https://pythoninstitute.org/verify/123",
            },
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertEqual(c_ok["verification_status"], "Evidence Submitted")
        self.assertFalse(c_ok["issuer_api_verified"])

        # Expired cert -> Not Verified
        c_exp = self.client.post(
            "/api/skillproof/certificates",
            json={"title": "AWS Cloud Practitioner", "issuer": "AWS", "skills": ["AWS"], "expiry_date": "2022-01-01"},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertTrue(c_exp["is_expired"])
        self.assertEqual(c_exp["verification_status"], "Not Verified")

        # Suspicious/fake cert -> Not Verified
        c_fake = self.client.post(
            "/api/skillproof/certificates",
            json={"title": "Sample Certificate Template for Demo Only", "issuer": "FakeCorp", "skills": ["Docker"]},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertTrue(c_fake["is_suspicious"])
        self.assertEqual(c_fake["verification_status"], "Not Verified")

        # Missing metadata -> Verification Unavailable
        c_miss = self.client.post(
            "/api/skillproof/certificates",
            json={"title": "", "issuer": "", "skills": ["Java"]},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertEqual(c_miss["verification_status"], "Verification Unavailable")

        # Owner isolation
        self.assertEqual(self.client.get("/api/skillproof/certificates", headers=self.headers_b).get_json()["data"]["total"], 0)

    def test_03_assessments_grading_and_job_matching_interconnection(self):
        # Answer keys must NEVER be leaked
        quiz = self.client.get("/api/skillproof/assessments/Python/intermediate", headers=self.headers_a).get_json()["data"]
        for q in quiz["questions"]:
            self.assertNotIn("answer", q)
            self.assertNotIn("explanation", q)

        # Fail attempt (<60%) -> Not Verified
        fail_res = self.client.post(
            "/api/skillproof/assessments/submit",
            json={"skill": "Python", "level": "intermediate", "answers": {"py_i1": "WRONG", "py_i2": "WRONG", "py_i3": "WRONG", "py_i4": "WRONG"}},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertEqual(fail_res["resulting_status"], "Not Verified")

        # Pass Beginner 100% -> Partially Verified (must pass Intermediate/Advanced for Verified)
        bank = SkillProofService.load_assessment_bank()["skills"]["Python"]
        beg_ans = {q["id"]: q["answer"] for q in bank["beginner"]}
        beg_res = self.client.post(
            "/api/skillproof/assessments/submit",
            json={"skill": "Python", "level": "beginner", "answers": beg_ans},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertEqual(beg_res["resulting_status"], "Partially Verified")

        # Pass Intermediate 100% -> Verified!
        int_ans = {q["id"]: q["answer"] for q in bank["intermediate"]}
        int_res = self.client.post(
            "/api/skillproof/assessments/submit",
            json={"skill": "Python", "level": "intermediate", "answers": int_ans},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertEqual(int_res["resulting_status"], "Verified")

        # Verify SkillProof feeds into JobMatchingEngine!
        verified_keys = SkillProofService.get_user_verified_skill_keys(self.uid)
        self.assertIn("python", verified_keys)
        job = {
            "job_id": "J1",
            "job_title": "Python Developer",
            "company": "ChennaiTech",
            "location": "Chennai",
            "required_skills": ["Python", "SQL"],
            "preferred_skills": [],
            "experience_required": "Fresher",
        }
        m_unverified = JobMatchingEngine.calculate_job_match(self.active_analysis, {"preferred_location": "Chennai"}, job, verified_skills=set())
        m_verified = JobMatchingEngine.calculate_job_match(self.active_analysis, {"preferred_location": "Chennai"}, job, verified_skills=verified_keys)
        self.assertEqual(m_verified["verified_matched_skills"], ["Python"])
        self.assertEqual(m_verified["unverified_matched_skills"], ["SQL"])
        self.assertGreater(m_verified["final_match_score"], m_unverified["final_match_score"])

        # Progress Tracker reflects SkillProof verification
        prog = self.client.get("/api/progress/overview", headers=self.headers_a).get_json()["data"]
        self.assertEqual(prog["counts"]["verified_skills"], 1)
        self.assertGreaterEqual(prog["counts"]["skillproof_assessments_taken"], 3)
        self.assertGreater(prog["verified_coverage_pct"], 0)

    def test_04_ats_jd_projects_resources_and_interview_followup(self):
        # Feature 4: ATS vs JD
        ats = self.client.post(
            "/api/resume/ats-match",
            json={"job_description": "Seeking a Data Engineer proficient in Python, SQL, Airflow, and Docker in Bengaluru."},
            headers=self.headers_a,
        )
        self.assertEqual(ats.status_code, 200)
        ad = ats.get_json()["data"]
        self.assertIn("Python", ad["matched_technical_keywords"])
        self.assertIn("SQL", ad["matched_technical_keywords"])
        self.assertIn("Docker", ad["missing_technical_keywords"])

        # Feature 6: Projects
        projs = self.client.get("/api/careers/projects?role_id=data_analyst", headers=self.headers_a).get_json()["data"]
        self.assertGreater(projs["total"], 0)
        self.assertIn("github_structure", projs["projects"][0])

        # Feature 7: Resources Free vs Paid (all HTTPS)
        free_res = self.client.get("/api/careers/resources?cost=free").get_json()["data"]
        paid_res = self.client.get("/api/careers/resources?cost=paid").get_json()["data"]
        self.assertGreater(free_res["total"], 0)
        self.assertGreater(paid_res["total"], 0)
        self.assertTrue(all(r["is_free"] and r["url"].startswith("https://") for r in free_res["resources"]))
        self.assertTrue(all((not r["is_free"]) and r["url"].startswith("https://") for r in paid_res["resources"]))

        # Feature 2: Mock Interview difficulty + mixed + follow_up_question
        sess = self.client.post(
            "/api/interview/sessions",
            json={"role_id": "software_developer", "category": "mixed", "difficulty": "advanced", "count": 4},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertEqual(sess["difficulty"], "advanced")
        self.assertEqual(sess["category"], "mixed")
        ans_res = self.client.post(
            "/api/interview/answer",
            json={"session_id": sess["id"], "question": sess["questions"][0]["question"], "answer": "I used Flask and SQL to solve the issue.", "keywords": ["jwt", "index", "sql"]},
            headers=self.headers_a,
        ).get_json()["data"]
        self.assertIn("follow_up_question", ans_res)
        self.assertIn("personality", ans_res["fairness_notice"].lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
