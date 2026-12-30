"""
Adaptive AI Learning Roadmap Blueprint (Module 3).
Endpoints (all JWT-protected and scoped to the logged-in user):
- GET  /api/roadmap/adaptive/<role_id>?hours_per_week=8
- POST /api/roadmap/progress
- POST /api/roadmap/assessment
"""

from flask import Blueprint, jsonify, request
from app.routes.auth import jwt_required
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.learning_progress import LearningProgressModel, AssessmentModel
from app.services.adaptive_roadmap_service import AdaptiveRoadmapService

adaptive_roadmap_bp = Blueprint("adaptive_roadmap", __name__, url_prefix="/api/roadmap")
ALLOWED_STATUSES = {"not_started", "in_progress", "completed"}


def _get_user_resume_skills(user_id: str) -> list:
    resumes = ResumeModel.find_by_user(user_id)
    if not resumes:
        return []
    analysis = ResumeAnalysisModel.find_by_resume_id(str(resumes[0].get("_id")))
    if not analysis or analysis.get("validation_status") != "VALID_RESUME":
        return []
    return list(analysis.get("technical_skills") or [])


@adaptive_roadmap_bp.route("/adaptive/<role_id>", methods=["GET"])
@jwt_required
def get_adaptive_roadmap(role_id):
    user = getattr(request, "current_user", None) or {}
    user_id = str(user.get("_id", user.get("id", "")))
    try:
        hours_per_week = float(request.args.get("hours_per_week", 8))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "hours_per_week must be a number."}), 400

    resume_skills = _get_user_resume_skills(user_id)
    progress = LearningProgressModel.get_user_progress(user_id)
    assessments = AssessmentModel.get_user_assessments(user_id)

    roadmap = AdaptiveRoadmapService.generate_roadmap(
        role_id=role_id,
        resume_skills=resume_skills,
        progress_records=progress,
        assessment_records=assessments,
        hours_per_week=hours_per_week,
    )
    if not roadmap:
        return jsonify({"success": False, "message": f"Unknown career role '{role_id}'."}), 404

    return jsonify({"success": True, "data": roadmap}), 200


@adaptive_roadmap_bp.route("/progress", methods=["POST"])
@jwt_required
def update_learning_progress():
    user = getattr(request, "current_user", None) or {}
    user_id = str(user.get("_id", user.get("id", "")))
    data = request.get_json(silent=True) or {}
    skill = str(data.get("skill") or "").strip()
    status = str(data.get("status") or "").strip().lower()

    if not skill or len(skill) > 80:
        return jsonify({"success": False, "message": "A valid skill name is required."}), 400
    if status not in ALLOWED_STATUSES:
        return jsonify({"success": False, "message": f"status must be one of: {', '.join(sorted(ALLOWED_STATUSES))}."}), 400

    saved = LearningProgressModel.set_skill_status(user_id, skill, status)
    return jsonify({"success": True, "message": f"Updated '{skill}' to '{status}'.", "data": saved}), 200


@adaptive_roadmap_bp.route("/assessment", methods=["POST"])
@jwt_required
def record_assessment():
    user = getattr(request, "current_user", None) or {}
    user_id = str(user.get("_id", user.get("id", "")))
    data = request.get_json(silent=True) or {}
    skill = str(data.get("skill") or "").strip()
    notes = str(data.get("notes") or "").strip()

    if not skill or len(skill) > 80:
        return jsonify({"success": False, "message": "A valid skill name is required."}), 400
    try:
        score = float(data.get("score"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "score must be a number between 0 and 100."}), 400
    if score < 0 or score > 100:
        return jsonify({"success": False, "message": "score must be between 0 and 100."}), 400

    saved = AssessmentModel.record_assessment(user_id, skill, score, notes)
    needs_revision = score < 60.0
    return jsonify({
        "success": True,
        "message": (
            f"Assessment recorded ({score}%). Revision and prerequisite refresher recommended."
            if needs_revision else f"Assessment recorded ({score}%)."
        ),
        "data": {**saved, "needs_revision": needs_revision},
    }), 201
