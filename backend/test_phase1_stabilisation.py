"""
Isolated regression test suite for Phase I Stabilisation (docs/AUDIT.md Critical & High fixes).
Uses mocked database/user lookups so it NEVER writes to or modifies live MongoDB Atlas data.
"""

import io
import os
import unittest
from unittest.mock import patch, MagicMock
from bson import ObjectId
import jwt
import datetime

from app import create_app
from app.config import Config
from app.db import Database
from app.models.user import UserModel
from app.routes.auth import _AUTH_USER_CACHE
from app.services.job_matching import JobMatchingEngine
from app.services.salary.model_engine import SalaryModelEngine


def _make_token(user_id, email, role="student"):
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "email": email,
            "name": "Test User",
            "role": role,
            "iat": now,
            "exp": now + datetime.timedelta(hours=1),
        },
        Config.JWT_SECRET_KEY,
        algorithm="HS256",
    )


class TestPhase1Stabilisation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Prevent connecting to live MongoDB during isolated regression tests
        with patch.object(Database, "initialize", lambda app=None: setattr(Database, "_initialized", True)):
            cls.app = create_app()
        cls.app.config["TESTING"] = True

    def setUp(self):
        self.client = self.app.test_client()
        _AUTH_USER_CACHE.clear()
        self.student_id = str(ObjectId())
        self.admin_id = str(ObjectId())
        self.student_user = {
            "_id": ObjectId(self.student_id),
            "name": "Student User",
            "email": "student@test.local",
            "role": "student",
            "auth_provider": "local",
        }
        self.admin_user = {
            "_id": ObjectId(self.admin_id),
            "name": "Admin User",
            "email": "admin@test.local",
            "role": "admin",
            "auth_provider": "local",
        }
        self.student_token = _make_token(self.student_id, "student@test.local", "student")
        self.admin_token = _make_token(self.admin_id, "admin@test.local", "admin")

    # 1. CRITICAL: RBAC on /api/admin/*
    def test_admin_routes_reject_unauthenticated_and_student(self):
        for path in ("/api/admin/datasets/ingest", "/api/admin/forecast/train"):
            res_no_auth = self.client.post(path)
            self.assertEqual(res_no_auth.status_code, 401, path)

            with patch.object(Database, "is_connected", return_value=True), \
                 patch.object(UserModel, "find_by_id", return_value=self.student_user):
                res_student = self.client.post(
                    path, headers={"Authorization": f"Bearer {self.student_token}"}
                )
            self.assertEqual(res_student.status_code, 403, path)

    def test_admin_route_allows_admin_role(self):
        fake_meta = {
            "_id": ObjectId(),
            "version": "v1.0",
            "source": "test",
            "total_records": 0,
            "valid_jobs": 0,
            "duplicate_count": 0,
            "status": "SUCCESS",
            "ingested_at": "2026-12-29T00:00:00Z",
        }
        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", return_value=self.admin_user), \
             patch("app.routes.admin.JobService.get_all_jobs", return_value=[]), \
             patch("app.routes.admin.DatasetMetadataModel.log_ingestion", return_value=fake_meta):
            res = self.client.post(
                "/api/admin/datasets/ingest",
                headers={"Authorization": f"Bearer {self.admin_token}"},
            )
        self.assertEqual(res.status_code, 200)

    def test_public_registration_cannot_assign_admin_role(self):
        with patch.object(UserModel, "get_collection", return_value=None):
            UserModel._in_memory_users.clear()
            doc = UserModel.create_user({
                "name": "Sneaky User",
                "email": "sneaky@test.local",
                "password": "Password123!",
                "role": "admin",
            })
            self.assertEqual(doc["role"], "student")
            UserModel._in_memory_users.clear()

    # 2. CRITICAL: /api/ai/semantic-match auth + payload limits
    def test_semantic_match_requires_auth_and_validates_payload(self):
        res_unauth = self.client.post("/api/ai/semantic-match", json={
            "resume_text": "Python developer",
            "job_description": "Python engineer",
        })
        self.assertEqual(res_unauth.status_code, 401)

        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", return_value=self.student_user):
            res_big = self.client.post(
                "/api/ai/semantic-match",
                headers={"Authorization": f"Bearer {self.student_token}"},
                json={"resume_text": "x" * 10001, "job_description": "ok"},
            )
            self.assertEqual(res_big.status_code, 400)

            res_bad_types = self.client.post(
                "/api/ai/semantic-match",
                headers={"Authorization": f"Bearer {self.student_token}"},
                json={"resume_text": "ok", "job_description": "ok", "candidate_skills": "not-a-list"},
            )
            self.assertEqual(res_bad_types.status_code, 400)

    # 3. HIGH: CORS rejects spoofed localhost and arbitrary vercel.app origins
    def test_cors_blocks_spoofed_and_unlisted_origins(self):
        for bad_origin in (
            "https://evil-localhost.com",
            "https://127.0.0.1.attacker.io",
            "https://random-attacker.vercel.app",
        ):
            res = self.client.options("/api/health", headers={"Origin": bad_origin})
            self.assertIsNone(res.headers.get("Access-Control-Allow-Origin"), bad_origin)

        for good_origin in (
            "https://careerlens-iota.vercel.app",
            "http://localhost:5173",
        ):
            res = self.client.options("/api/health", headers={"Origin": good_origin})
            self.assertEqual(res.headers.get("Access-Control-Allow-Origin"), good_origin)

    # 4. HIGH: Production secret validation fails closed
    def test_production_env_fails_closed_on_default_secrets(self):
        with patch.object(Config, "ENV", "production"), \
             patch.object(Config, "SECRET_KEY", "default_secret_key_change_me"), \
             patch.object(Config, "JWT_SECRET_KEY", "default_jwt_secret_key_change_me"), \
             patch.dict(os.environ, {"TESTING": "false"}, clear=False):
            with self.assertRaises(RuntimeError):
                Config.validate_production_env(fail_closed=True)

    # 5. HIGH: Resume upload magic-byte check, size cap, and path traversal guard
    def test_resume_upload_rejects_spoofed_pdf_and_empty_file(self):
        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", return_value=self.student_user):
            res_spoof = self.client.post(
                "/api/resume/upload",
                headers={"Authorization": f"Bearer {self.student_token}"},
                data={"resume": (io.BytesIO(b"not a real pdf"), "fake.pdf")},
                content_type="multipart/form-data",
            )
            self.assertEqual(res_spoof.status_code, 400)
            self.assertIn("not a valid PDF", res_spoof.get_json()["message"])

            res_empty = self.client.post(
                "/api/resume/upload",
                headers={"Authorization": f"Bearer {self.student_token}"},
                data={"resume": (io.BytesIO(b""), "empty.pdf")},
                content_type="multipart/form-data",
            )
            self.assertEqual(res_empty.status_code, 400)

    def test_resume_path_traversal_blocked(self):
        from app.routes.resume import _resolve_safe_resume_path
        with self.assertRaises(ValueError):
            _resolve_safe_resume_path("../../app/config.py")
        with self.assertRaises(ValueError):
            _resolve_safe_resume_path("uploads/resumes/../../../etc/passwd")

    def test_flask_max_content_length_configured(self):
        self.assertIsNotNone(self.app.config.get("MAX_CONTENT_LENGTH"))
        self.assertGreaterEqual(self.app.config["MAX_CONTENT_LENGTH"], Config.MAX_FILE_SIZE)

    # 6. HIGH: Experience scoring bug fixed for freshers on senior roles
    def test_fresher_does_not_get_100_percent_on_senior_role(self):
        resume = {"technical_skills": ["Python", "SQL"], "education": [{"degree": "B.Tech"}]}
        user = {"experience_level": "Student", "education": "B.Tech", "preferred_job_role": "Software Engineer", "preferred_location": "Remote"}
        senior_job = {
            "job_id": "J1",
            "job_title": "Senior Software Engineer",
            "required_skills": ["Python", "SQL"],
            "preferred_skills": [],
            "experience_required": "5+ years",
            "location": "Remote",
        }
        entry_job = dict(senior_job, job_id="J2", job_title="Software Engineer", experience_required="Fresher")

        res_senior = JobMatchingEngine.calculate_job_match(resume, user, senior_job)
        res_entry = JobMatchingEngine.calculate_job_match(resume, user, entry_job)
        self.assertLess(res_senior["breakdown"]["experience"], res_entry["breakdown"]["experience"])
        self.assertEqual(res_senior["breakdown"]["experience"], 3.75)  # 25% of 15

    # 7. HIGH: /api/jobs/recommended re-fetches full resume doc when analysis missing
    def test_recommended_fetches_full_resume_doc_when_unanalyzed(self):
        rid = ObjectId()
        slim_resume = {"_id": rid, "file_path": "uploads/resumes/missing.pdf"}
        full_resume = {"_id": rid, "file_path": "uploads/resumes/missing.pdf", "file_data_base64": "JVBERi0="}
        seen_docs = []

        def fake_pipeline(doc, uid):
            seen_docs.append(doc)
            return {
                "validation_status": "VALID_RESUME",
                "resume_score": 80,
                "technical_skills": ["Python"],
                "raw_text": "Python resume",
            }

        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", return_value=self.student_user), \
             patch("app.routes.job.ResumeModel.find_by_user", return_value=[slim_resume]), \
             patch("app.routes.job.ResumeModel.find_by_id_and_user", return_value=full_resume) as mock_full, \
             patch("app.routes.job.ResumeAnalysisModel.find_by_resume_id", return_value=None), \
             patch("app.routes.resume.execute_resume_analysis_pipeline", side_effect=fake_pipeline), \
             patch("app.routes.job.ProviderFactory.get_provider") as mock_prov, \
             patch("app.routes.job.JobService.find_verified_jobs", return_value=[]):
            mock_prov.return_value.search_jobs.return_value = {"success": True, "jobs": []}
            res = self.client.get(
                "/api/jobs/recommended",
                headers={"Authorization": f"Bearer {self.student_token}"},
            )
        self.assertEqual(res.status_code, 200)
        mock_full.assert_called_once_with(str(rid), self.student_id)
        self.assertEqual(seen_docs[0].get("file_data_base64"), "JVBERi0=")

    # 8. HIGH: Salary response explicitly marks synthetic data
    def test_salary_prediction_flags_synthetic_data(self):
        engine = SalaryModelEngine.get_instance()
        pred = engine.predict_salary_curve(
            domain="TECHNOLOGY",
            country="IN",
            city="Bengaluru",
            experience_years=2.0,
            seniority="junior",
            education="bachelor",
            skills=["Python"],
        )
        self.assertTrue(pred.get("is_synthetic_data"))
        self.assertEqual(pred.get("data_source_type"), "synthetic_benchmark")
        self.assertIn("synthetic", pred.get("data_source_disclaimer", "").lower())
        self.assertNotEqual(pred.get("data_freshness"), "Labor Market Data Q4 2026")


if __name__ == "__main__":
    unittest.main()
