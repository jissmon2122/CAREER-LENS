"""
Isolated unit & API tests for CareerLens 2.0 Module 2: Multi-Career Recommendation Engine.
Zero writes to live MongoDB Atlas.
"""

import datetime
import os
import subprocess
import sys
import unittest
from unittest.mock import patch
from bson import ObjectId
import jwt

from app import create_app
from app.config import Config
from app.db import Database
from app.models.user import UserModel
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.career_recommendation import CareerRecommendationModel
from app.routes.auth import _AUTH_USER_CACHE
from app.services.career_recommendation_service import CareerRecommendationService


def _make_token(user_id, email):
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "email": email, "name": "Test", "role": "student", "iat": now, "exp": now + datetime.timedelta(hours=1)},
        Config.JWT_SECRET_KEY,
        algorithm="HS256",
    )


AI_ENGINEER_ANALYSIS = {
    "validation_status": "VALID_RESUME",
    "raw_text": (
        "Skills\nPython, PyTorch, TensorFlow, Deep Learning, NLP, Keras, OpenCV, Docker, REST API.\n"
        "Projects\nBuilt an NLP transformer classifier in PyTorch achieving 92% F1 on 10000 samples.\n"
        "Deployed a Computer Vision detection model with OpenCV and Flask inside Docker.\n"
    ),
    "technical_skills": ["Python", "PyTorch", "TensorFlow", "Deep Learning", "NLP", "Keras", "OpenCV", "Docker", "REST API"],
    "soft_skills": ["Problem Solving"],
    "projects": [
        {"title": "NLP Classifier", "description": "Built an NLP transformer classifier in PyTorch."},
    ],
    "skill_evidence": [
        {"skill": "PyTorch", "evidence": [{"section": "projects", "evidence_sentence": "Built an NLP transformer classifier in PyTorch achieving 92% F1 on 10000 samples."}]},
        {"skill": "Python", "evidence": [{"section": "skills", "evidence_sentence": "Python, PyTorch, TensorFlow, Deep Learning, NLP, Keras, OpenCV, Docker, REST API."}]},
    ],
}


class TestModule2CareerRecommendations(unittest.TestCase):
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
        CareerRecommendationModel._in_memory_store.clear()

        self.uid = str(ObjectId())
        self.user = {"_id": ObjectId(self.uid), "name": "Cand", "email": "c@test.local", "role": "student"}
        self.token = _make_token(self.uid, "c@test.local")

    def test_ai_engineer_not_ranked_as_data_analyst(self):
        """Proves an AI Engineer resume is NOT ranked as Data Analyst solely because both list Python."""
        for method in ("hybrid", "skill_overlap", "tfidf", "bm25"):
            out = CareerRecommendationService.recommend(AI_ENGINEER_ANALYSIS, method=method, top_k=5)
            recs = out["recommendations"]
            self.assertEqual(len(recs), 5)
            titles = [r["title"] for r in recs]
            self.assertEqual(titles[0], "AI Engineer", f"{method} ranked {titles}")
            # Data Analyst must not outrank AI Engineer or Machine Learning Engineer
            self.assertNotIn("Data Analyst", titles[:2], f"{method} wrongly promoted Data Analyst: {titles}")

            ai_rec = recs[0]
            self.assertIn("skill_overlap", ai_rec["score_breakdown"])
            self.assertIn("tfidf", ai_rec["score_breakdown"])
            self.assertIn("bm25", ai_rec["score_breakdown"])
            self.assertTrue(len(ai_rec["matched_skills"]) >= 5)
            self.assertTrue(len(ai_rec["resume_evidence"]) >= 1)
            self.assertIn("PyTorch", ai_rec["resume_evidence"][0]["sentence"])

    def test_python_only_resume_caps_generic_overlap_for_data_analyst(self):
        python_only = {
            "raw_text": "Skills: Python, Git",
            "technical_skills": ["Python", "Git"],
            "soft_skills": [],
            "skill_evidence": [],
        }
        out = CareerRecommendationService.recommend(python_only, method="skill_overlap", top_k=10)
        by_id = {r["role_id"]: r for r in out["recommendations"]}
        # Without Power BI/Tableau/Excel/etc., Data Analyst overlap score stays very low
        self.assertLess(by_id["data_analyst"]["compatibility_score"], 15.0)
        self.assertEqual(len(by_id["data_analyst"]["matched_differentiators"]), 0)

    def test_api_roles_and_recommendations_flow(self):
        res_roles = self.client.get("/api/careers/roles")
        self.assertEqual(res_roles.status_code, 200)
        self.assertGreaterEqual(res_roles.get_json()["data"]["total"], 10)

        rid = ObjectId()
        ResumeModel._in_memory_resumes.append({"_id": rid, "user_id": ObjectId(self.uid), "uploaded_at": datetime.datetime.now(datetime.timezone.utc)})
        ResumeAnalysisModel._in_memory_analyses[str(rid)] = dict(AI_ENGINEER_ANALYSIS, _id=ObjectId(), resume_id=rid, user_id=ObjectId(self.uid))

        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", return_value=self.user), \
             patch.object(ResumeModel, "get_collection", return_value=None), \
             patch.object(ResumeAnalysisModel, "get_collection", return_value=None), \
             patch.object(CareerRecommendationModel, "get_collection", return_value=None):
            res_rec = self.client.get(
                "/api/careers/recommendations?method=hybrid",
                headers={"Authorization": f"Bearer {self.token}"},
            )
            self.assertEqual(res_rec.status_code, 200)
            data = res_rec.get_json()["data"]
            self.assertEqual(len(data["recommendations"]), 5)
            self.assertEqual(data["recommendations"][0]["title"], "AI Engineer")

            res_bad = self.client.get(
                "/api/careers/recommendations?method=invalid_algo",
                headers={"Authorization": f"Bearer {self.token}"},
            )
            self.assertEqual(res_bad.status_code, 400)

            res_hist = self.client.get(
                "/api/careers/history",
                headers={"Authorization": f"Bearer {self.token}"},
            )
            self.assertEqual(res_hist.status_code, 200)
            self.assertEqual(res_hist.get_json()["data"]["total"], 1)

    def test_eval_script_does_not_fabricate_labels(self):
        script = os.path.join(os.path.dirname(__file__), "scripts", "evaluate_career_recommendations.py")
        proc = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("No synthetic labels were generated", proc.stdout)


if __name__ == "__main__":
    unittest.main()
