"""
Isolated unit & API tests for CareerLens 2.0 Module 3: Adaptive AI Learning Roadmap.
Zero writes to live MongoDB Atlas.
"""

import datetime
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
from app.models.learning_progress import LearningProgressModel, AssessmentModel
from app.routes.auth import _AUTH_USER_CACHE
from app.services.adaptive_roadmap_service import AdaptiveRoadmapService


def _make_token(uid, email):
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode(
        {"sub": str(uid), "email": email, "name": "Test", "role": "student", "iat": now, "exp": now + datetime.timedelta(hours=1)},
        Config.JWT_SECRET_KEY,
        algorithm="HS256",
    )


class TestModule3AdaptiveRoadmap(unittest.TestCase):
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
        LearningProgressModel._in_memory_store.clear()
        AssessmentModel._in_memory_store.clear()

        self.uid = str(ObjectId())
        self.uid_b = str(ObjectId())
        self.user_a = {"_id": ObjectId(self.uid), "name": "A", "email": "a@test.local", "role": "student"}
        self.user_b = {"_id": ObjectId(self.uid_b), "name": "B", "email": "b@test.local", "role": "student"}
        self.token_a = _make_token(self.uid, "a@test.local")
        self.token_b = _make_token(self.uid_b, "b@test.local")

    def _mock_user(self, uid):
        return self.user_a if str(uid) == self.uid else (self.user_b if str(uid) == self.uid_b else None)

    def test_topological_order_and_cycle_detection(self):
        skills_meta = AdaptiveRoadmapService.load_graph()["skills"]
        order = AdaptiveRoadmapService.topological_sort(["Power BI", "PyTorch", "Kubernetes"], skills_meta)
        self.assertLess(order.index("SQL"), order.index("Power BI"))
        self.assertLess(order.index("Excel"), order.index("Power BI"))
        self.assertLess(order.index("Python"), order.index("PyTorch"))
        self.assertLess(order.index("Deep Learning"), order.index("PyTorch"))
        self.assertLess(order.index("Docker"), order.index("Kubernetes"))
        self.assertLess(order.index("Linux"), order.index("Docker"))

        cyclic = {
            "A": {"prerequisites": ["B"], "level": "beginner"},
            "B": {"prerequisites": ["A"], "level": "beginner"},
        }
        with self.assertRaises(ValueError):
            AdaptiveRoadmapService.topological_sort(["A"], cyclic)

    def test_verified_resources_use_https(self):
        skills_meta = AdaptiveRoadmapService.load_graph()["skills"]
        for sk, meta in skills_meta.items():
            for res in meta.get("resources", []):
                self.assertTrue(res["url"].startswith("https://"), f"Non-HTTPS URL for {sk}: {res['url']}")
            for cert in meta.get("certifications", []):
                self.assertTrue(cert["url"].startswith("https://"), f"Non-HTTPS cert URL for {sk}")

    def test_adaptive_recalculation_on_completion_and_low_score(self):
        with patch.object(Database, "is_connected", return_value=True), \
             patch.object(UserModel, "find_by_id", side_effect=self._mock_user), \
             patch.object(ResumeModel, "get_collection", return_value=None), \
             patch.object(ResumeAnalysisModel, "get_collection", return_value=None), \
             patch.object(LearningProgressModel, "get_collection", return_value=None), \
             patch.object(AssessmentModel, "get_collection", return_value=None):
            # Initial roadmap: Power BI locked because SQL and Excel aren't mastered
            r1 = self.client.get(
                "/api/roadmap/adaptive/data_analyst?hours_per_week=10",
                headers={"Authorization": f"Bearer {self.token_a}"},
            )
            self.assertEqual(r1.status_code, 200)
            steps1 = {s["skill"]: s for s in r1.get_json()["data"]["ordered_steps"]}
            self.assertEqual(steps1["SQL"]["status"], "ready")
            self.assertEqual(steps1["Power BI"]["status"], "locked")

            # Mark SQL and Excel completed -> unlocks Power BI
            self.client.post("/api/roadmap/progress", headers={"Authorization": f"Bearer {self.token_a}"}, json={"skill": "SQL", "status": "completed"})
            self.client.post("/api/roadmap/progress", headers={"Authorization": f"Bearer {self.token_a}"}, json={"skill": "Excel", "status": "completed"})
            r2 = self.client.get("/api/roadmap/adaptive/data_analyst?hours_per_week=10", headers={"Authorization": f"Bearer {self.token_a}"})
            steps2 = {s["skill"]: s for s in r2.get_json()["data"]["ordered_steps"]}
            self.assertEqual(steps2["Power BI"]["status"], "ready")

            # User B must NOT see User A's progress
            rb = self.client.get("/api/roadmap/adaptive/data_analyst?hours_per_week=10", headers={"Authorization": f"Bearer {self.token_b}"})
            steps_b = {s["skill"]: s for s in rb.get_json()["data"]["ordered_steps"]}
            self.assertEqual(steps_b["Power BI"]["status"], "locked")

            # Low quiz score (40%) on Power BI triggers revision & prerequisite refresher on SQL/Excel
            a_res = self.client.post(
                "/api/roadmap/assessment",
                headers={"Authorization": f"Bearer {self.token_a}"},
                json={"skill": "Power BI", "score": 40},
            )
            self.assertEqual(a_res.status_code, 201)
            self.assertTrue(a_res.get_json()["data"]["needs_revision"])

            r3 = self.client.get("/api/roadmap/adaptive/data_analyst?hours_per_week=10", headers={"Authorization": f"Bearer {self.token_a}"})
            steps3 = {s["skill"]: s for s in r3.get_json()["data"]["ordered_steps"]}
            self.assertEqual(steps3["Power BI"]["status"], "needs_revision")
            self.assertEqual(steps3["SQL"]["status"], "recommended_revision")
            self.assertEqual(steps3["Excel"]["status"], "recommended_revision")

            # Unknown role returns 404; bad inputs return 400
            self.assertEqual(self.client.get("/api/roadmap/adaptive/nonexistent_role", headers={"Authorization": f"Bearer {self.token_a}"}).status_code, 404)
            self.assertEqual(self.client.post("/api/roadmap/assessment", headers={"Authorization": f"Bearer {self.token_a}"}, json={"skill": "SQL", "score": 150}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
