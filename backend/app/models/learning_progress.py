"""
Persistence models for Module 3: learning_progress and assessments.
Strictly scoped to the authenticated user. Separate from resume-extracted skills.
"""

from datetime import datetime, timezone
from bson import ObjectId
from app.db import get_collection


class LearningProgressModel:
    COLLECTION_NAME = "learning_progress"
    _in_memory_store = {}

    @staticmethod
    def get_collection():
        return get_collection(LearningProgressModel.COLLECTION_NAME)

    @staticmethod
    def set_skill_status(user_id, skill, status):
        uid = str(user_id)
        skill_key = skill.strip().lower()
        now = datetime.now(timezone.utc)
        doc = {
            "user_id": uid,
            "skill_key": skill_key,
            "skill": skill.strip(),
            "status": status,  # not_started | in_progress | completed
            "source": "learner_progress",
            "updated_at": now,
        }
        coll = LearningProgressModel.get_collection()
        if coll is not None:
            coll.update_one({"user_id": uid, "skill_key": skill_key}, {"$set": doc}, upsert=True)
            saved = coll.find_one({"user_id": uid, "skill_key": skill_key})
            return LearningProgressModel.to_json(saved)

        doc["_id"] = ObjectId()
        LearningProgressModel._in_memory_store[(uid, skill_key)] = doc
        return LearningProgressModel.to_json(doc)

    @staticmethod
    def get_user_progress(user_id):
        uid = str(user_id)
        coll = LearningProgressModel.get_collection()
        if coll is not None:
            docs = list(coll.find({"user_id": uid}))
            return [LearningProgressModel.to_json(d) for d in docs]
        return [
            LearningProgressModel.to_json(d)
            for (u, _), d in LearningProgressModel._in_memory_store.items()
            if u == uid
        ]

    @staticmethod
    def to_json(doc):
        if not doc:
            return None
        return {
            "id": str(doc.get("_id", "")),
            "user_id": str(doc.get("user_id", "")),
            "skill": doc.get("skill", ""),
            "skill_key": doc.get("skill_key", ""),
            "status": doc.get("status", "not_started"),
            "source": doc.get("source", "learner_progress"),
            "updated_at": doc.get("updated_at").isoformat() if isinstance(doc.get("updated_at"), datetime) else str(doc.get("updated_at", "")),
        }


class AssessmentModel:
    COLLECTION_NAME = "assessments"
    _in_memory_store = []

    @staticmethod
    def get_collection():
        return get_collection(AssessmentModel.COLLECTION_NAME)

    @staticmethod
    def record_assessment(user_id, skill, score, notes=""):
        uid = str(user_id)
        now = datetime.now(timezone.utc)
        doc = {
            "user_id": uid,
            "skill_key": skill.strip().lower(),
            "skill": skill.strip(),
            "score": round(float(score), 1),
            "notes": (notes or "")[:500],
            "source": "practice_assessment",
            "created_at": now,
        }
        coll = AssessmentModel.get_collection()
        if coll is not None:
            res = coll.insert_one(doc)
            doc["_id"] = res.inserted_id
            return AssessmentModel.to_json(doc)

        doc["_id"] = ObjectId()
        AssessmentModel._in_memory_store.append(doc)
        return AssessmentModel.to_json(doc)

    @staticmethod
    def get_user_assessments(user_id):
        uid = str(user_id)
        coll = AssessmentModel.get_collection()
        if coll is not None:
            docs = list(coll.find({"user_id": uid}).sort("created_at", -1).limit(200))
            return [AssessmentModel.to_json(d) for d in docs]
        docs = [d for d in AssessmentModel._in_memory_store if d.get("user_id") == uid]
        docs.sort(key=lambda d: d.get("created_at") or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        return [AssessmentModel.to_json(d) for d in docs[:200]]

    @staticmethod
    def to_json(doc):
        if not doc:
            return None
        return {
            "id": str(doc.get("_id", "")),
            "user_id": str(doc.get("user_id", "")),
            "skill": doc.get("skill", ""),
            "skill_key": doc.get("skill_key", ""),
            "score": doc.get("score", 0.0),
            "notes": doc.get("notes", ""),
            "source": doc.get("source", "practice_assessment"),
            "created_at": doc.get("created_at").isoformat() if isinstance(doc.get("created_at"), datetime) else str(doc.get("created_at", "")),
        }
