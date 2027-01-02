"""
Isolated Unit & API Integration Tests for CareerLens 2.0:
- Module 5: Mock Interview (+ Feature 8 Communication Coach)
- Module 7: Employability Summary
- Feature 1: Career Twin (consent, update, delete)
- Feature 2: What-If Simulator (no mutation of real resume)
- Feature 3: Skill Proof Matrix (honest evidence tiers, externally_verified=False)
- Feature 4: Placement Drive Intelligence (Met / Not met / Could not determine)
- Feature 5: Application Analyzer (CRUD, owner isolation, no guessed rejection reason)
- Feature 6: Daily Career Missions (adaptive difficulty + streak)
- Feature 7: Skill Drift Detector (INSUFFICIENT_DATA guard + real delta calculation)
- Feature 9: Anonymous Peer Benchmarking (STRICTLY hides cohorts < 10)
- Feature 10: Opportunity Agent (source + date, requires_user_approval=True)
- CareerLens AI Mentor (grounded in user data, confirmation guard, honest fallback)

Strictly isolated: patches Database / collections to in-memory only (NEVER touches live Atlas).
"""

import datetime
import unittest
from datetime import date, timedelta
from unittest.mock import patch

import jwt
from bson import ObjectId
from app import create_app
from app.config import Config
from app.models.phase2_collections import (
    InterviewSessionModel,
    InterviewAnswerModel,
    CareerTwinModel,
    PlacementDriveModel,
    ApplicationModel,
    DailyMissionModel,
    NotificationModel,
    ChatHistoryModel,
)
from app.models.learning_progress import LearningProgressModel, AssessmentModel
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.job import JobModel
from app.routes.auth import _AUTH_USER_CACHE
from app.services.career_ops_service import CareerOpsService
from app.services.career_twin_service import CareerTwinService
from app.services.placement_service import PlacementService
from app.services.mock_interview_service import MockInterviewService


def _make_token(uid, email, role="student"):
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode(
        {"sub": str(uid), "email": email, "name": "Test", "role": role, "iat": now, "exp": now + datetime.timedelta(hours=1)},
        Config.JWT_SECRET_KEY,
        algorithm="HS256",
    )


class TestCareerLensPhase2Suite(unittest.TestCase):
    def setUp(self):
        # Clear in-memory stores before every test
        for cls in (
            InterviewSessionModel,
            InterviewAnswerModel,
            CareerTwinModel,
            PlacementDriveModel,
            ApplicationModel,
            DailyMissionModel,
            NotificationModel,
            ChatHistoryModel,
        ):
            cls._mem = []
        LearningProgressModel._in_memory_store = {}
        AssessmentModel._in_memory_store = []
        _AUTH_USER_CACHE.clear()

        self.user_a = str(ObjectId())
        self.user_b = str(ObjectId())
        self.user_doc_a = {"_id": self.user_a, "email": "alice@test.local", "full_name": "Alice", "role": "student"}
        self.user_doc_b = {"_id": self.user_b, "email": "bob@test.local", "full_name": "Bob", "role": "student"}

        self.sample_analysis = {
            "_id": ObjectId(),
            "resume_id": str(ObjectId()),
            "validation_status": "VALID_RESUME",
            "technical_skills": ["Python", "SQL", "Flask", "Docker"],
            "soft_skills": ["Communication"],
            "raw_text": "Built CareerLens Flask API using Python, SQL, and Docker for job analytics.",
            "resume_score": 78,
            "ats_score": 82,
            "education": [{"degree": "B.Tech CSE", "year": "2026"}],
            "projects": [{"title": "CareerLens Analytics API", "description": "Built using Python, Flask, SQL, and Docker."}],
            "certifications": ["Python Essentials"],
            "work_experience": [],
            "skill_evidence": [
                {"skill": "Python", "evidence": [{"evidence_sentence": "Built CareerLens Flask API using Python."}]}
            ],
        }

        self.patches = [
            patch("app.db.Database.initialize", return_value=None),
            patch("app.db.Database.get_db", return_value=None),
            patch("app.db.Database.is_connected", return_value=True),
            patch("app.models.phase2_collections.get_collection", return_value=None),
            patch("app.models.learning_progress.get_collection", return_value=None),
            patch("app.models.user.UserModel.find_by_id", side_effect=lambda uid: self.user_doc_a if str(uid) == self.user_a else (self.user_doc_b if str(uid) == self.user_b else None)),
            patch.object(ResumeModel, "find_by_user", side_effect=lambda uid: [{"_id": self.sample_analysis["resume_id"]}] if str(uid) == self.user_a else []),
            patch.object(ResumeAnalysisModel, "find_by_resume_id", return_value=self.sample_analysis),
            patch.object(JobModel, "get_collection", return_value=None),
        ]
        for p in self.patches:
            p.start()

        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        self.headers_a = {"Authorization": f"Bearer {_make_token(self.user_a, 'alice@test.local', 'student')}"}
        self.headers_b = {"Authorization": f"Bearer {_make_token(self.user_b, 'bob@test.local', 'student')}"}

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_01_mock_interview_and_communication_coach(self):
        # Create session -> personalized from resume project
        r = self.client.post("/api/interview/sessions", json={"role_id": "software_developer", "category": "technical", "count": 3}, headers=self.headers_a)
        self.assertEqual(r.status_code, 201)
        data = r.get_json()["data"]
        self.assertEqual(data["evaluator_mode"], "deterministic_rubric_fallback")
        self.assertIn("not a hiring probability", data["disclaimer"].lower())
        self.assertTrue(any(q.get("personalized_from_resume") for q in data["questions"]))

        # Evaluate answer
        ans = (
            "First, I built the REST API with JWT validation and proper 400 and 401 status codes. "
            "During my project, I added pagination and query limits because large responses hurt latency. "
            "For example, I tested error handling with automated unit tests and verified the result."
        )
        r2 = self.client.post(
            "/api/interview/answer",
            json={"session_id": data["id"], "question": data["questions"][0]["question"], "answer": ans, "keywords": ["jwt", "status", "validate", "pagination", "error"]},
            headers=self.headers_a,
        )
        self.assertEqual(r2.status_code, 201)
        ev = r2.get_json()["data"]
        self.assertGreater(ev["overall_score"], 50)
        self.assertIn("never accent", ev["fairness_notice"].lower())

        # Empty answer rejected
        r3 = self.client.post("/api/interview/answer", json={"question": "Q?", "answer": ""}, headers=self.headers_a)
        self.assertEqual(r3.status_code, 400)

        # History is owner-isolated
        ha = self.client.get("/api/interview/history", headers=self.headers_a).get_json()["data"]
        hb = self.client.get("/api/interview/history", headers=self.headers_b).get_json()["data"]
        self.assertEqual(len(ha["sessions"]), 1)
        self.assertEqual(len(hb["sessions"]), 0)

        # Feature 8 Communication Coach (email mode)
        rc = self.client.post(
            "/api/interview/communication-feedback",
            json={"mode": "email", "text": "Dear Hiring Manager, please find attached my updated resume for the Data Analyst interview opportunity. I would appreciate your feedback on next steps. Best regards, Alice"},
            headers=self.headers_a,
        )
        self.assertEqual(rc.status_code, 200)
        self.assertEqual(rc.get_json()["data"]["score"], 100)

    def test_02_career_twin_what_if_skill_proof_and_employability(self):
        # Update Career Twin with consent
        put = self.client.put(
            "/api/career-twin",
            json={"consent_granted": True, "target_roles": ["data_analyst"], "declared_skills": ["Excel"]},
            headers=self.headers_a,
        )
        self.assertEqual(put.status_code, 200)

        AssessmentModel.record_assessment(self.user_a, "SQL", 85.0)
        LearningProgressModel.set_skill_status(self.user_a, "Git", "completed")

        twin = self.client.get("/api/career-twin", headers=self.headers_a).get_json()["data"]
        self.assertTrue(twin["consent_granted"])
        proof_map = {p["skill"].lower(): p for p in twin["skill_proof"]}
        self.assertFalse(proof_map["python"]["externally_verified"])
        self.assertIn("project_demonstrated", proof_map["python"]["evidence_tiers"])
        self.assertIn("assessment_demonstrated", proof_map["sql"]["evidence_tiers"])
        self.assertEqual(proof_map["excel"]["highest_tier"], "self_declared")

        # Feature 2 What-If Simulator must NOT mutate real resume skills
        skills_before = list(self.sample_analysis["technical_skills"])
        sim = self.client.post(
            "/api/simulator/what-if",
            json={"add_skills": ["Power BI", "Tableau", "Snowflake"], "target_role_id": "data_analyst"},
            headers=self.headers_a,
        )
        self.assertEqual(sim.status_code, 200)
        sd = sim.get_json()["data"]
        self.assertEqual(self.sample_analysis["technical_skills"], skills_before)
        self.assertGreaterEqual(sd["focus_role_change"]["score_delta"], 0)
        self.assertIn("not modified", sd["disclaimer"].lower())

        # Module 7 Employability Summary (now includes Verified Skill Coverage from SkillProof = 6 components)
        emp = self.client.get("/api/employability/summary?role_id=software_developer", headers=self.headers_a)
        self.assertEqual(emp.status_code, 200)
        ed = emp.get_json()["data"]
        self.assertIn("not a probability of getting hired", ed["disclaimer"].lower())
        self.assertEqual(len(ed["components"]), 6)

        # Delete Career Twin prefs
        dl = self.client.delete("/api/career-twin", headers=self.headers_a)
        self.assertEqual(dl.status_code, 200)
        twin2 = self.client.get("/api/career-twin", headers=self.headers_a).get_json()["data"]
        self.assertFalse(twin2["consent_granted"])

    def test_03_placement_drive_conservative_eligibility(self):
        notice = (
            "Company: Acme Analytics\n"
            "Role: Graduate Data Engineer\n"
            "Minimum CGPA: 7.5\n"
            "No active backlogs allowed.\n"
            "Eligible degrees: B.Tech, MCA\n"
            "Batch: 2026\n"
            "Required skills: Python, SQL, Power BI\n"
            "Rounds: Online Assessment, Technical Interview, HR Interview\n"
        )
        # Missing student CGPA & backlogs => MUST be 'Could not determine', overall 'Needs manual verification'
        r1 = self.client.post("/api/placement/analyze", json={"notice_text": notice, "degree": "B.Tech", "graduation_year": 2026}, headers=self.headers_a)
        self.assertEqual(r1.status_code, 201)
        ev1 = r1.get_json()["data"]["evaluation"]
        self.assertEqual(ev1["overall_status"], "Needs manual verification")
        statuses = {c["criterion"]: c["status"] for c in ev1["criteria"]}
        self.assertEqual(statuses["CGPA Requirement"], "Could not determine")
        self.assertEqual(statuses["Backlogs"], "Could not determine")
        self.assertEqual(statuses["Degree"], "Met")
        self.assertEqual(statuses["Graduation Year"], "Met")

        # Below CGPA => Not eligible
        r2 = self.client.post("/api/placement/analyze", json={"notice_text": notice, "cgpa": 6.8, "active_backlogs": 0, "degree": "B.Tech", "graduation_year": 2026}, headers=self.headers_a)
        self.assertEqual(r2.get_json()["data"]["evaluation"]["overall_status"], "Not eligible")

        # Fully meeting => Eligible
        r3 = self.client.post("/api/placement/analyze", json={"notice_text": notice, "cgpa": 8.4, "active_backlogs": 0, "degree": "B.Tech", "graduation_year": 2026}, headers=self.headers_a)
        self.assertEqual(r3.get_json()["data"]["evaluation"]["overall_status"], "Eligible")

        # History owner-isolated
        drives_a = self.client.get("/api/placement/drives", headers=self.headers_a).get_json()["data"]["total"]
        drives_b = self.client.get("/api/placement/drives", headers=self.headers_b).get_json()["data"]["total"]
        self.assertEqual(drives_a, 3)
        self.assertEqual(drives_b, 0)

    def test_04_applications_missions_drift_benchmark_opportunity_mentor(self):
        # Feature 5: Application Analyzer CRUD & owner isolation
        bad = self.client.post("/api/applications", json={"company": "X", "role": "Y", "stage": "magic"}, headers=self.headers_a)
        self.assertEqual(bad.status_code, 400)
        created = self.client.post("/api/applications", json={"company": "Zoho", "role": "Backend Engineer", "stage": "interview", "outcome": "pending"}, headers=self.headers_a).get_json()["data"]
        self.assertEqual(self.client.delete(f"/api/applications/{created['id']}", headers=self.headers_b).status_code, 404)
        listing = self.client.get("/api/applications", headers=self.headers_a).get_json()["data"]
        self.assertEqual(listing["analytics"]["total_applications"], 1)
        self.assertIn("never guesses", listing["analytics"]["rejection_reason_notice"].lower())
        self.assertEqual(self.client.delete(f"/api/applications/{created['id']}", headers=self.headers_a).status_code, 200)

        # Feature 6: Daily Missions + streak
        AssessmentModel.record_assessment(self.user_a, "Python", 85.0)
        m1 = self.client.get("/api/missions/today", headers=self.headers_a).get_json()["data"]
        self.assertEqual(m1["difficulty"], "intermediate")
        first_id = m1["missions"][0]["id"]
        self.client.post("/api/missions/complete", json={"mission_id": first_id}, headers=self.headers_a)
        m2 = self.client.get("/api/missions/today", headers=self.headers_a).get_json()["data"]
        self.assertTrue(m2["missions"][0]["completed"])
        self.assertGreaterEqual(m2["streak_days"], 1)

        # Feature 7: Skill Drift INSUFFICIENT_DATA guard + real calculation
        ins = CareerOpsService.compute_skill_drift([{"posted_at": "2026-09-01", "required_skills": ["Python"]}])
        self.assertEqual(ins["status"], "INSUFFICIENT_DATA")
        synth_jobs = (
            [{"posted_at": "2025-01-10", "required_skills": ["Java"]} for _ in range(12)]
            + [{"posted_at": "2025-02-10", "required_skills": ["Java"]} for _ in range(5)]
            + [{"posted_at": "2026-01-10", "required_skills": ["Kubernetes", "Python"]} for _ in range(12)]
            + [{"posted_at": "2026-02-10", "required_skills": ["Kubernetes"]} for _ in range(5)]
        )
        drift = CareerOpsService.compute_skill_drift(synth_jobs, user_skills=["Python"])
        self.assertEqual(drift["status"], "OK")
        self.assertTrue(any(g["skill"] == "kubernetes" for g in drift["growing"]))
        self.assertTrue(any(d["skill"] == "java" for d in drift["declining"]))

        # Feature 9: Peer Benchmarking STRICTLY hides cohorts < 10
        hidden = CareerOpsService.compute_peer_benchmark([60, 70, 80, 90, 50, 65, 75, 85, 95], 80.0, "Test")
        self.assertTrue(hidden["hidden"])
        self.assertNotIn("percentile", hidden)
        shown = CareerOpsService.compute_peer_benchmark([50, 55, 60, 65, 70, 75, 80, 85, 90, 95], 80.0, "Test")
        self.assertFalse(shown["hidden"])
        self.assertEqual(shown["cohort_size"], 10)
        self.assertIn("percentile", shown)

        # Endpoint with only 1 user => hidden
        bm_api = self.client.get("/api/benchmarking", headers=self.headers_a).get_json()["data"]
        self.assertTrue(bm_api["hidden"])

        # Feature 10: Opportunity Agent (source, date, requires_user_approval, no auto-apply)
        fake_jobs = [{"job_id": "J1", "title": "Python Developer", "company": "DemoCorp", "location": "Remote", "provider": "Adzuna", "posted_at": "2026-10-01", "required_skills": ["Python", "Kubernetes"], "application_url": "https://example.com/j1"}]
        with patch("app.services.job_service.JobService.find_verified_jobs", return_value=fake_jobs):
            opp = self.client.get("/api/opportunity-agent/feed", headers=self.headers_a).get_json()["data"]
        self.assertEqual(len(opp["opportunities"]), 1)
        self.assertTrue(opp["opportunities"][0]["requires_user_approval"])
        self.assertEqual(opp["opportunities"][0]["source"], "Adzuna")
        self.assertIn("never applies", opp["auto_apply_notice"].lower())

        # Mentor chat: grounded + honest fallback + mutation confirmation guard
        chat = self.client.post("/api/mentor/chat", json={"message": "Change my target role to AI Engineer and tell me which career suits me"}, headers=self.headers_a)
        self.assertEqual(chat.status_code, 200)
        cd = chat.get_json()["data"]
        self.assertEqual(cd["mode"], "limited_deterministic_fallback")
        self.assertIsNotNone(cd["pending_confirmation"])
        self.assertTrue(cd["ai_generated_label"])
        hist = self.client.get("/api/mentor/history", headers=self.headers_a).get_json()["data"]["history"]
        self.assertEqual(len(hist), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
