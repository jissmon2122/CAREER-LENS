"""
Owner-scoped MongoDB persistence models (with in-memory fallback) for CareerLens 2.0
Next & Stretch collections:
- interview_sessions, interview_answers
- career_twin_profiles
- placement_drives
- applications
- daily_missions
- notifications
- chat_history
"""

from datetime import datetime, timezone
from bson import ObjectId
from app.db import get_collection


def _iso(val):
    return val.isoformat() if isinstance(val, datetime) else str(val or "")


def _clean_doc(doc):
    if not doc:
        return None
    out = dict(doc)
    out["id"] = str(out.pop("_id", ""))
    for k, v in list(out.items()):
        if isinstance(v, datetime):
            out[k] = v.isoformat()
    return out


class BaseUserCollection:
    COLLECTION_NAME = ""
    _mem = []

    @classmethod
    def get_collection(cls):
        return get_collection(cls.COLLECTION_NAME)

    @classmethod
    def insert(cls, user_id, data):
        now = datetime.now(timezone.utc)
        doc = {**data, "user_id": str(user_id), "created_at": now, "updated_at": now}
        coll = cls.get_collection()
        if coll is not None:
            res = coll.insert_one(doc)
            doc["_id"] = res.inserted_id
            return _clean_doc(doc)
        doc["_id"] = ObjectId()
        cls._mem.append(doc)
        return _clean_doc(doc)

    @classmethod
    def list_by_user(cls, user_id, limit=50):
        uid = str(user_id)
        coll = cls.get_collection()
        if coll is not None:
            docs = list(coll.find({"user_id": uid}).sort("updated_at", -1).limit(limit))
            return [_clean_doc(d) for d in docs]
        rows = [d for d in cls._mem if d.get("user_id") == uid]
        rows.sort(key=lambda d: d.get("updated_at") or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        return [_clean_doc(d) for d in rows[:limit]]

    @classmethod
    def find_one_by_user(cls, user_id, doc_id):
        uid = str(user_id)
        coll = cls.get_collection()
        if coll is not None:
            try:
                return _clean_doc(coll.find_one({"_id": ObjectId(str(doc_id)), "user_id": uid}))
            except Exception:
                return None
        for d in cls._mem:
            if str(d.get("_id")) == str(doc_id) and d.get("user_id") == uid:
                return _clean_doc(d)
        return None

    @classmethod
    def upsert_by_user_key(cls, user_id, key_filter, data):
        uid = str(user_id)
        now = datetime.now(timezone.utc)
        filt = {"user_id": uid, **key_filter}
        doc = {**data, **filt, "updated_at": now}
        coll = cls.get_collection()
        if coll is not None:
            coll.update_one(filt, {"$set": doc, "$setOnInsert": {"created_at": now}}, upsert=True)
            return _clean_doc(coll.find_one(filt))
        for existing in cls._mem:
            if all(existing.get(k) == v for k, v in filt.items()):
                existing.update(doc)
                return _clean_doc(existing)
        doc["_id"] = ObjectId()
        doc["created_at"] = now
        cls._mem.append(doc)
        return _clean_doc(doc)

    @classmethod
    def delete_by_user(cls, user_id, doc_id):
        uid = str(user_id)
        coll = cls.get_collection()
        if coll is not None:
            try:
                return coll.delete_one({"_id": ObjectId(str(doc_id)), "user_id": uid}).deleted_count > 0
            except Exception:
                return False
        before = len(cls._mem)
        cls._mem = [d for d in cls._mem if not (str(d.get("_id")) == str(doc_id) and d.get("user_id") == uid)]
        return len(cls._mem) < before


class InterviewSessionModel(BaseUserCollection):
    COLLECTION_NAME = "interview_sessions"
    _mem = []


class InterviewAnswerModel(BaseUserCollection):
    COLLECTION_NAME = "interview_answers"
    _mem = []


class CareerTwinModel(BaseUserCollection):
    COLLECTION_NAME = "career_twin_profiles"
    _mem = []


class PlacementDriveModel(BaseUserCollection):
    COLLECTION_NAME = "placement_drives"
    _mem = []


class ApplicationModel(BaseUserCollection):
    COLLECTION_NAME = "applications"
    _mem = []


class DailyMissionModel(BaseUserCollection):
    COLLECTION_NAME = "daily_missions"
    _mem = []


class NotificationModel(BaseUserCollection):
    COLLECTION_NAME = "notifications"
    _mem = []


class ChatHistoryModel(BaseUserCollection):
    COLLECTION_NAME = "chat_history"
    _mem = []
