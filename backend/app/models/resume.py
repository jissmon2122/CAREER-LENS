from datetime import datetime
from bson import ObjectId
from app.db import get_collection

class ResumeModel:
    """Resumes Collection Model & Operations with fallback in-memory store."""
    
    COLLECTION_NAME = 'resumes'
    _in_memory_resumes = []

    @staticmethod
    def get_collection():
        return get_collection(ResumeModel.COLLECTION_NAME)

    @staticmethod
    def create_resume(user_id, original_filename, stored_filename, file_path, file_type, file_size, file_data_base64=None):
        """Create a resume document in MongoDB or in-memory fallback."""
        coll = ResumeModel.get_collection()
        now = datetime.utcnow()
        user_obj_id = ObjectId(user_id) if isinstance(user_id, str) else user_id
        
        doc = {
            "user_id": user_obj_id,
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "file_path": file_path,
            "file_type": file_type,
            "file_size": file_size,
            "file_data_base64": file_data_base64,
            "uploaded_at": now,
            "status": "uploaded"  # Statuses: uploaded -> processing -> processed / failed
        }
        
        if coll is not None:
            res = coll.insert_one(doc)
            doc["_id"] = res.inserted_id
        else:
            doc["_id"] = ObjectId()
            ResumeModel._in_memory_resumes.append(doc)

        return doc

    @staticmethod
    def find_by_user(user_id, include_base64=False):
        """Retrieve all resumes owned by a specific user (User Data Isolation). Omits heavy base64 by default for memory optimization."""
        user_id_str = str(user_id)
        coll = ResumeModel.get_collection()
        if coll is not None:
            try:
                user_obj_id = ObjectId(user_id_str)
                projection = None if include_base64 else {"file_data_base64": 0}
                cursor = coll.find({"user_id": user_obj_id}, projection=projection).sort("uploaded_at", -1)
                return list(cursor)
            except Exception:
                return []
        
        # In-memory filter
        resumes = [
            r for r in sorted(ResumeModel._in_memory_resumes, key=lambda x: x["uploaded_at"], reverse=True)
            if str(r.get("user_id")) == user_id_str
        ]
        if not include_base64:
            return [{k: v for k, v in r.items() if k != "file_data_base64"} for r in resumes]
        return resumes

    @staticmethod
    def find_by_id_and_user(resume_id, user_id):
        """Find a specific resume owned by user."""
        resume_id_str = str(resume_id)
        user_id_str = str(user_id)
        coll = ResumeModel.get_collection()
        if coll is not None:
            try:
                r_id = ObjectId(resume_id_str)
                u_id = ObjectId(user_id_str)
                return coll.find_one({"_id": r_id, "user_id": u_id})
            except Exception:
                return None

        for r in ResumeModel._in_memory_resumes:
            if str(r.get("_id")) == resume_id_str and str(r.get("user_id")) == user_id_str:
                return r
        return None

    @staticmethod
    def delete_by_id_and_user(resume_id, user_id):
        """Delete a resume document strictly scoped to its owner."""
        resume_id_str = str(resume_id)
        user_id_str = str(user_id)
        coll = ResumeModel.get_collection()
        if coll is not None:
            try:
                res = coll.delete_one({"_id": ObjectId(resume_id_str), "user_id": ObjectId(user_id_str)})
                return res.deleted_count > 0
            except Exception:
                return False

        before = len(ResumeModel._in_memory_resumes)
        ResumeModel._in_memory_resumes = [
            r for r in ResumeModel._in_memory_resumes
            if not (str(r.get("_id")) == resume_id_str and str(r.get("user_id")) == user_id_str)
        ]
        return len(ResumeModel._in_memory_resumes) < before

    @staticmethod
    def to_json(doc):
        """Format resume MongoDB document to API response dict."""
        if not doc:
            return None
        return {
            "id": str(doc.get("_id", "")),
            "user_id": str(doc.get("user_id", "")),
            "original_filename": doc.get("original_filename", ""),
            "stored_filename": doc.get("stored_filename", ""),
            "file_path": doc.get("file_path", ""),
            "file_type": doc.get("file_type", ""),
            "file_size": doc.get("file_size", 0),
            "uploaded_at": doc.get("uploaded_at").isoformat() if isinstance(doc.get("uploaded_at"), datetime) else str(doc.get("uploaded_at", "")),
            "status": doc.get("status", "uploaded")
        }
