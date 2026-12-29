"""
Isolated tests for CareerLens 2.0 Module 1: Advanced AI Resume Intelligence.
Never writes to live MongoDB Atlas (uses in-memory fallback / patched DB).
"""

import io
import os
import subprocess
import sys
import tempfile
import unittest
import datetime
from unittest.mock import patch
from bson import ObjectId
import jwt

from app import create_app
from app.config import Config
from app.db import Database
from app.models.user import UserModel
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.routes.auth import _AUTH_USER_CACHE
from app.services.docx_service import DocxService
from app.services.resume_intelligence_service import ResumeIntelligenceService


SAMPLE_RESUME_TEXT = """Contact
Email: student@example.edu
Phone: +91 9876543210

Education
B.Tech in Computer Science, Example College, 2026

Skills
Python, SQL, Power BI, Flask
No experience with Java.

Projects
Worked on dashboard
Built an automated sales ETL pipeline using Python and SQL processing 50000 records.
"""


def _make_docx_bytes(text: str) -> bytes:
    from docx import Document
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_pdf_bytes(text: str) -> bytes:
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text)
    raw = doc.tobytes()
    doc.close()
    return raw


def _make_token(user_id, email):
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "email": email,
            "name": "Test Student",
            "role": "student",
            "iat": now,
            "exp": now + datetime.timedelta(hours=1),
        },
        Config.JWT_SECRET_KEY,
        algorithm="HS256",
    )


class TestModule1ResumeIntelligence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(Database, "initialize", lambda app=None: setattr(Database, "_initialized", True)):
            cls.app = create_app()
        cls.app.config["TESTING"] = True

    def setUp(self):
        self.client = self.app.test_client()
        _AUTH_USER_CACHE.clear()
        ResumeModel._in_memory_resumes.clear()
        ResumeAnalysisModel._in_memory_analyses.clear()

        self.user_a_id = str(ObjectId())
        self.user_b_id = str(ObjectId())
        self.user_a = {"_id": ObjectId(self.user_a_id), "name": "A", "email": "a@test.local", "role": "student"}
        self.user_b = {"_id": ObjectId(self.user_b_id), "name": "B", "email": "b@test.local", "role": "student"}
        self.token_a = _make_token(self.user_a_id, "a@test.local")
        self.token_b = _make_token(self.user_b_id, "b@test.local")
        self.created_files = []

    def tearDown(self):
        for p in self.created_files:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass

    def _mock_user(self, uid):
        return self.user_a if str(uid) == self.user_a_id else (self.user_b if str(uid) == self.user_b_id else None)

    def test_contextual_extraction_evidence_and_negation(self):
        res = ResumeIntelligenceService.enrich_analysis(
            SAMPLE_RESUME_TEXT,
            sections_detected=["contact", "education", "skills", "projects"],
            contact_info={"email_present": True, "phone_present": True},
        )
        self.assertIn("Python", res["technical_skills"])
        self.assertIn("SQL", res["technical_skills"])
        self.assertIn("Flask", res["technical_skills"])
        self.assertNotIn("Java", res["technical_skills"])
        self.assertTrue(any(m["skill"] == "Java" for m in res["negated_mentions_excluded"]))

        # Every extracted skill must have exact supporting sentence present in source text
        for item in res["skill_evidence"]:
            self.assertGreaterEqual(item["evidence_count"], 1)
            for ev in item["evidence"]:
                self.assertIn(ev["evidence_sentence"], SAMPLE_RESUME_TEXT)

        # Missing sections & weak bullet checks
        missing_names = {m["section"] for m in res["missing_sections"]}
        self.assertIn("experience", missing_names)
        self.assertIn("certifications", missing_names)
        self.assertTrue(any("Worked on dashboard" in w["text"] for w in res["weak_descriptions"]))

        meta = res["extraction_metadata"]
        self.assertEqual(meta["method"], "hybrid_contextual_taxonomy")
        self.assertEqual(meta["baseline_method"], "regex_dictionary_baseline")

    def test_docx_upload_analyze_and_delete_isolation(self):
        docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
        self.assertTrue(DocxService.is_valid_docx_bytes(docx_bytes))

        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", side_effect=self._mock_user), \
             patch.object(ResumeModel, "get_collection", return_value=None), \
             patch.object(ResumeAnalysisModel, "get_collection", return_value=None):
            up_res = self.client.post(
                "/api/resume/upload",
                headers={"Authorization": f"Bearer {self.token_a}"},
                data={"resume": (io.BytesIO(docx_bytes), "candidate_resume.docx")},
                content_type="multipart/form-data",
            )
            self.assertEqual(up_res.status_code, 201, up_res.get_json())
            resume_obj = up_res.get_json()["data"]["resume"]
            resume_id = resume_obj["id"]
            self.created_files.append(os.path.join(os.path.dirname(__file__), resume_obj["file_path"]))

            an_res = self.client.post(
                f"/api/resume/analyze/{resume_id}",
                headers={"Authorization": f"Bearer {self.token_a}"},
            )
            self.assertEqual(an_res.status_code, 200, an_res.get_json())
            analysis = an_res.get_json()["data"]["analysis"]
            self.assertEqual(analysis["validation_status"], "VALID_RESUME")
            self.assertIn("Python", analysis["technical_skills"])
            self.assertNotIn("Java", analysis["technical_skills"])
            self.assertTrue(len(analysis["skill_evidence"]) >= 3)

            # User B cannot delete User A's resume
            del_b = self.client.delete(
                f"/api/resume/{resume_id}",
                headers={"Authorization": f"Bearer {self.token_b}"},
            )
            self.assertEqual(del_b.status_code, 404)

            # User A can delete own resume
            del_a = self.client.delete(
                f"/api/resume/{resume_id}",
                headers={"Authorization": f"Bearer {self.token_a}"},
            )
            self.assertEqual(del_a.status_code, 200)
            self.assertFalse(os.path.exists(self.created_files[-1]))

    def test_pdf_upload_and_analyze_end_to_end(self):
        pdf_bytes = _make_pdf_bytes(SAMPLE_RESUME_TEXT)
        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", side_effect=self._mock_user), \
             patch.object(ResumeModel, "get_collection", return_value=None), \
             patch.object(ResumeAnalysisModel, "get_collection", return_value=None):
            up_res = self.client.post(
                "/api/resume/upload",
                headers={"Authorization": f"Bearer {self.token_a}"},
                data={"resume": (io.BytesIO(pdf_bytes), "candidate_resume.pdf")},
                content_type="multipart/form-data",
            )
            self.assertEqual(up_res.status_code, 201)
            resume_obj = up_res.get_json()["data"]["resume"]
            self.created_files.append(os.path.join(os.path.dirname(__file__), resume_obj["file_path"]))

            an_res = self.client.post(
                f"/api/resume/analyze/{resume_obj['id']}",
                headers={"Authorization": f"Bearer {self.token_a}"},
            )
            self.assertEqual(an_res.status_code, 200)
            analysis = an_res.get_json()["data"]["analysis"]
            self.assertIn("Python", analysis["technical_skills"])
            self.assertTrue(analysis["skill_evidence"])

    def test_bad_files_rejected_with_clear_error(self):
        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", side_effect=self._mock_user):
            bad_docx = self.client.post(
                "/api/resume/upload",
                headers={"Authorization": f"Bearer {self.token_a}"},
                data={"resume": (io.BytesIO(b"fake docx content"), "spoof.docx")},
                content_type="multipart/form-data",
            )
            self.assertEqual(bad_docx.status_code, 400)
            self.assertIn("DOCX", bad_docx.get_json()["message"])

            bad_ext = self.client.post(
                "/api/resume/upload",
                headers={"Authorization": f"Bearer {self.token_a}"},
                data={"resume": (io.BytesIO(b"hello"), "notes.txt")},
                content_type="multipart/form-data",
            )
            self.assertEqual(bad_ext.status_code, 400)
            self.assertIn("pdf", bad_ext.get_json()["message"].lower())
            self.assertIn("docx", bad_ext.get_json()["message"].lower())

    def test_eval_script_does_not_fabricate_labels(self):
        script = os.path.join(os.path.dirname(__file__), "scripts", "evaluate_resume_extraction.py")
        proc = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("No synthetic labels were generated", proc.stdout)


if __name__ == "__main__":
    unittest.main()
