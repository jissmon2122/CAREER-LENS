"""
Module 7 (Employability Summary), Feature 1 (Career Twin),
Feature 2 (What-If Simulator), Feature 3 (Skill Proof) Blueprint.
"""
from flask import Blueprint, jsonify, request
from app.routes.auth import jwt_required
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.learning_progress import LearningProgressModel, AssessmentModel
from app.models.phase2_collections import (
    CareerTwinModel,
    InterviewAnswerModel,
    ApplicationModel,
)
from app.services.career_twin_service import CareerTwinService

career_twin_bp = Blueprint("career_twin", __name__, url_prefix="/api")


def _load_latest_analysis(user_id: str):
    resumes = ResumeModel.find_by_user(user_id)
    if not resumes:
        return {}
    doc = ResumeAnalysisModel.find_by_resume_id(str(resumes[0].get("_id")))
    if not doc or doc.get("validation_status") != "VALID_RESUME":
        return {}
    return ResumeAnalysisModel.to_json(doc)


@career_twin_bp.route("/career-twin", methods=["GET"])
@jwt_required
def get_career_twin():
    user_id = str(request.current_user.get("_id"))
    stored = CareerTwinModel.list_by_user(user_id, limit=1)
    twin_prefs = stored[0] if stored else {"consent_granted": False, "target_roles": [], "declared_skills": [], "preferences": {}}

    analysis = _load_latest_analysis(user_id)
    progress = LearningProgressModel.get_user_progress(user_id)
    assessments = AssessmentModel.get_user_assessments(user_id)
    interviews = InterviewAnswerModel.list_by_user(user_id, limit=50)
    applications = ApplicationModel.list_by_user(user_id, limit=50)

    proof = CareerTwinService.build_skill_proof_matrix(
        analysis, progress, assessments, twin_prefs.get("declared_skills", [])
    )

    return jsonify({
        "success": True,
        "data": {
            "consent_granted": bool(twin_prefs.get("consent_granted", False)),
            "target_roles": twin_prefs.get("target_roles", []),
            "declared_skills": twin_prefs.get("declared_skills", []),
            "education": analysis.get("education", []),
            "projects": analysis.get("projects", []),
            "certifications": analysis.get("certifications", []),
            "experience": analysis.get("work_experience", []),
            "skill_proof": proof,
            "counts": {
                "progress_records": len(progress),
                "assessments": len(assessments),
                "interview_answers": len(interviews),
                "applications": len(applications),
            },
        },
    }), 200


@career_twin_bp.route("/career-twin", methods=["PUT"])
@jwt_required
def update_career_twin():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    payload = {
        "consent_granted": bool(data.get("consent_granted", False)),
        "target_roles": [str(r)[:60] for r in (data.get("target_roles") or [])[:10]] if isinstance(data.get("target_roles"), list) else [],
        "declared_skills": [str(s)[:60] for s in (data.get("declared_skills") or [])[:50]] if isinstance(data.get("declared_skills"), list) else [],
    }
    saved = CareerTwinModel.upsert_by_user_key(user_id, {}, payload)
    return jsonify({"success": True, "message": "Career Twin updated.", "data": saved}), 200


@career_twin_bp.route("/career-twin", methods=["DELETE"])
@jwt_required
def delete_career_twin():
    user_id = str(request.current_user.get("_id"))
    existing = CareerTwinModel.list_by_user(user_id, limit=5)
    for item in existing:
        CareerTwinModel.delete_by_user(user_id, item["id"])
    return jsonify({"success": True, "message": "Career Twin preferences deleted."}), 200


@career_twin_bp.route("/simulator/what-if", methods=["POST"])
@jwt_required
def what_if_simulation():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    add_skills = data.get("add_skills") or []
    if isinstance(add_skills, str):
        add_skills = [s.strip() for s in add_skills.split(",") if s.strip()]
    if not isinstance(add_skills, list):
        return jsonify({"success": False, "message": "add_skills must be a list or comma-separated string."}), 400
    target_role_id = str(data.get("target_role_id") or "").strip() or None

    analysis = _load_latest_analysis(user_id)
    result = CareerTwinService.simulate_what_if(analysis, add_skills=add_skills[:30], target_role_id=target_role_id)
    return jsonify({"success": True, "data": result}), 200


@career_twin_bp.route("/employability/summary", methods=["GET"])
@jwt_required
def employability_summary():
    user_id = str(request.current_user.get("_id"))
    target_role_id = (request.args.get("role_id") or "software_developer").strip().lower()
    analysis = _load_latest_analysis(user_id)
    progress = LearningProgressModel.get_user_progress(user_id)
    assessments = AssessmentModel.get_user_assessments(user_id)
    interviews = InterviewAnswerModel.list_by_user(user_id, limit=50)
    applications = ApplicationModel.list_by_user(user_id, limit=50)

    from app.services.skill_proof_service import SkillProofService
    sp_status = SkillProofService.build_unified_status(user_id, analysis)

    summary = CareerTwinService.build_employability_summary(
        analysis, progress, assessments, interviews, applications,
        target_role_id=target_role_id,
        skillproof_summary=sp_status.get("summary"),
    )
    return jsonify({"success": True, "data": summary}), 200


@career_twin_bp.route("/skill-proof", methods=["GET"])
@jwt_required
def get_skill_proof():
    user_id = str(request.current_user.get("_id"))
    stored = CareerTwinModel.list_by_user(user_id, limit=1)
    declared = stored[0].get("declared_skills", []) if stored else []
    analysis = _load_latest_analysis(user_id)
    progress = LearningProgressModel.get_user_progress(user_id)
    assessments = AssessmentModel.get_user_assessments(user_id)
    proof = CareerTwinService.build_skill_proof_matrix(analysis, progress, assessments, declared)
    return jsonify({
        "success": True,
        "data": {
            "skills": proof,
            "honesty_notice": "Skill proof distinguishes self-declared, resume-supported, project-demonstrated, and internal practice assessments. CareerLens does not falsely claim third-party credential verification.",
        },
    }), 200
