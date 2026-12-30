"""
Multi-Career Recommendation API Blueprint (Module 2).
Endpoints:
- GET /api/careers/roles : List supported canonical career roles
- GET /api/careers/recommendations : Top 5 career paths for authenticated user's latest valid resume
- GET /api/careers/history : Saved recommendation runs for authenticated user
"""

from flask import Blueprint, jsonify, request
from app.routes.auth import jwt_required
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.career_recommendation import CareerRecommendationModel
from app.services.career_recommendation_service import (
    CareerRecommendationService,
    SUPPORTED_METHODS,
)

careers_bp = Blueprint("careers", __name__, url_prefix="/api/careers")


@careers_bp.route("/roles", methods=["GET"])
def list_career_roles():
    roles = CareerRecommendationService.get_roles()
    return jsonify({
        "success": True,
        "data": {
            "total": len(roles),
            "roles": roles,
            "supported_methods": list(SUPPORTED_METHODS),
        },
    }), 200


@careers_bp.route("/recommendations", methods=["GET"])
@jwt_required
def get_career_recommendations():
    user = getattr(request, "current_user", None) or {}
    user_id = str(user.get("_id", user.get("id", "")))
    method = (request.args.get("method") or "hybrid").strip().lower()
    if method not in SUPPORTED_METHODS:
        return jsonify({
            "success": False,
            "message": f"Unsupported method '{method}'. Allowed: {', '.join(SUPPORTED_METHODS)}.",
            "error": "INVALID_METHOD",
        }), 400

    my_resumes = ResumeModel.find_by_user(user_id)
    if not my_resumes:
        return jsonify({
            "success": False,
            "status": "RESUME_REQUIRED",
            "message": "Please upload and analyze your resume first to receive career recommendations.",
        }), 400

    latest_resume_id = str(my_resumes[0].get("_id"))
    analysis_doc = ResumeAnalysisModel.find_by_resume_id(latest_resume_id)
    if not analysis_doc:
        return jsonify({
            "success": False,
            "status": "ANALYSIS_REQUIRED",
            "message": "Please analyze your uploaded resume first.",
        }), 400

    analysis_json = ResumeAnalysisModel.to_json(analysis_doc)
    if analysis_json.get("validation_status") != "VALID_RESUME":
        return jsonify({
            "success": False,
            "status": "INVALID_DOCUMENT",
            "message": "Career recommendations are unavailable for non-resume documents.",
        }), 400

    rec_result = CareerRecommendationService.recommend(analysis_json, method=method, top_k=5)
    CareerRecommendationModel.save_recommendations(
        user_id=user_id,
        resume_id=latest_resume_id,
        algorithm=rec_result["algorithm"],
        recommendations=rec_result["recommendations"],
        comparison_summary=rec_result["comparison_summary"],
    )

    return jsonify({
        "success": True,
        "data": rec_result,
    }), 200


@careers_bp.route("/history", methods=["GET"])
@jwt_required
def get_career_history():
    user = getattr(request, "current_user", None) or {}
    user_id = str(user.get("_id", user.get("id", "")))
    history = CareerRecommendationModel.find_by_user(user_id, limit=10)
    return jsonify({
        "success": True,
        "data": {
            "history": history,
            "total": len(history),
        },
    }), 200
