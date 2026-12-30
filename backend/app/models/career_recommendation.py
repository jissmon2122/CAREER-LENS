from datetime import datetime, timezone
from bson import ObjectId
from app.db import get_collection


class CareerRecommendationModel:
    """Persistence for Multi-Career Recommendations (Module 2), strictly scoped per user."""

    COLLECTION_NAME = "career_recommendations"
    _in_memory_store = {}

    @staticmethod
    def get_collection():
        return get_collection(CareerRecommendationModel.COLLECTION_NAME)

    @staticmethod
    def save_recommendations(user_id, resume_id, algorithm, recommendations, comparison_summary=None):
        coll = CareerRecommendationModel.get_collection()
        now = datetime.now(timezone.utc)
        uid_str = str(user_id)
        rid_str = str(resume_id)

        doc = {
            "user_id": uid_str,
            "resume_id": rid_str,
            "algorithm": algorithm,
            "recommendations": recommendations,
            "comparison_summary": comparison_summary or {},
            "created_at": now,
            "updated_at": now,
        }

        if coll is not None:
            coll.update_one(
                {"user_id": uid_str, "resume_id": rid_str, "algorithm": algorithm},
                {"$set": doc},
                upsert=True,
            )
            saved = coll.find_one({"user_id": uid_str, "resume_id": rid_str, "algorithm": algorithm})
            return CareerRecommendationModel.to_json(saved)

        key = f"{uid_str}_{rid_str}_{algorithm}"
        doc["_id"] = ObjectId()
        CareerRecommendationModel._in_memory_store[key] = doc
        return CareerRecommendationModel.to_json(doc)

    @staticmethod
    def find_by_user(user_id, limit=10):
        uid_str = str(user_id)
        coll = CareerRecommendationModel.get_collection()
        if coll is not None:
            docs = list(coll.find({"user_id": uid_str}).sort("updated_at", -1).limit(limit))
            return [CareerRecommendationModel.to_json(d) for d in docs]

        matches = [
            d for d in CareerRecommendationModel._in_memory_store.values()
            if d.get("user_id") == uid_str
        ]
        matches.sort(key=lambda d: d.get("updated_at") or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        return [CareerRecommendationModel.to_json(d) for d in matches[:limit]]

    @staticmethod
    def to_json(doc):
        if not doc:
            return None
        return {
            "id": str(doc.get("_id", "")),
            "user_id": str(doc.get("user_id", "")),
            "resume_id": str(doc.get("resume_id", "")),
            "algorithm": doc.get("algorithm", "hybrid"),
            "recommendations": doc.get("recommendations", []),
            "comparison_summary": doc.get("comparison_summary", {}),
            "updated_at": doc.get("updated_at").isoformat() if isinstance(doc.get("updated_at"), datetime) else str(doc.get("updated_at", "")),
        }
