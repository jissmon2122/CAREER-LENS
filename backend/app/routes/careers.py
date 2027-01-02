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


@careers_bp.route("/projects", methods=["GET"])
@jwt_required
def get_project_recommendations():
    """Feature 6: Curated practical project & GitHub portfolio recommendations."""
    import json
    import os

    role_id = (request.args.get("role_id") or "").strip().lower()
    user = getattr(request, "current_user", None) or {}
    user_id = str(user.get("_id", user.get("id", "")))

    cand_skills = set()
    my_resumes = ResumeModel.find_by_user(user_id)
    if my_resumes:
        doc = ResumeAnalysisModel.find_by_resume_id(str(my_resumes[0].get("_id")))
        if doc and doc.get("validation_status") == "VALID_RESUME":
            cand_skills = {str(s).lower() for s in (doc.get("technical_skills") or [])}

    cat_path = os.path.join(os.path.dirname(__file__), "..", "data", "project_catalog.json")
    with open(cat_path, "r", encoding="utf-8") as f:
        projects = json.load(f).get("projects", [])

    ranked = []
    for p in projects:
        if role_id and role_id not in [r.lower() for r in p.get("roles", [])]:
            continue
        techs = p.get("technologies") or []
        gaps_addressed = [t for t in techs if t.lower() not in cand_skills]
        matched = [t for t in techs if t.lower() in cand_skills]
        ranked.append({
            **p,
            "matched_technologies": matched,
            "skill_gaps_addressed": gaps_addressed,
        })

    if not ranked:
        ranked = [
            {**p, "matched_technologies": [], "skill_gaps_addressed": p.get("technologies", [])}
            for p in projects
        ]
    ranked.sort(key=lambda x: (-len(x["skill_gaps_addressed"]), x["title"]))
    return jsonify({
        "success": True,
        "data": {"role_id": role_id or "all", "projects": ranked, "total": len(ranked)},
    }), 200


@careers_bp.route("/resources", methods=["GET"])
def get_learning_resources():
    """Feature 7: Curated official learning resources & certifications explicitly labelled Free vs Paid."""
    import json
    import os

    cost_filter = (request.args.get("cost") or "all").strip().lower()
    skill_filter = (request.args.get("skill") or "").strip().lower()

    res_path = os.path.join(os.path.dirname(__file__), "..", "data", "verified_resources.json")
    with open(res_path, "r", encoding="utf-8") as f:
        skills_data = json.load(f).get("skills", {})

    items = []
    for skill_name, meta in skills_data.items():
        if skill_filter and skill_filter not in skill_name.lower():
            continue
        for r in meta.get("resources", []):
            is_free = "paid" not in str(r.get("type", "")).lower()
            cost_type = "Free" if is_free else "Paid"
            if cost_filter == "free" and not is_free:
                continue
            if cost_filter == "paid" and is_free:
                continue
            items.append({
                "skill": skill_name,
                "title": r["title"],
                "url": r["url"],
                "category": "Learning Resource",
                "type": r.get("type", "Official Docs"),
                "cost_type": cost_type,
                "is_free": is_free,
            })
        for c in meta.get("certifications", []):
            if cost_filter == "free":
                continue
            items.append({
                "skill": skill_name,
                "title": c["title"],
                "issuer": c.get("issuer", ""),
                "url": c["url"],
                "category": "Certification Exam",
                "type": "Certification Provider",
                "cost_type": "Paid Exam",
                "is_free": False,
            })

    return jsonify({
        "success": True,
        "data": {
            "total": len(items),
            "cost_filter": cost_filter,
            "resources": items,
            "honesty_notice": "Only verified official documentation portals and real certification provider homepages are listed — no invented course links.",
        },
    }), 200
