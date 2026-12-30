"""Feature 4: Placement Drive Intelligence Blueprint."""
from flask import Blueprint, jsonify, request
from app.routes.auth import jwt_required
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.phase2_collections import PlacementDriveModel
from app.services.placement_service import PlacementService

placement_bp = Blueprint("placement", __name__, url_prefix="/api/placement")


@placement_bp.route("/analyze", methods=["POST"])
@jwt_required
def analyze_placement_drive():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    notice_text = str(data.get("notice_text") or "").strip()
    if not notice_text:
        return jsonify({"success": False, "message": "notice_text is required."}), 400
    if len(notice_text) > 15000:
        return jsonify({"success": False, "message": "Placement notice exceeds 15,000 characters."}), 400

    # Student profile criteria (never assume missing values meet requirements)
    student_profile = {
        "cgpa": data.get("cgpa") if data.get("cgpa") not in ("", None) else None,
        "active_backlogs": data.get("active_backlogs") if data.get("active_backlogs") not in ("", None) else None,
        "degree": str(data.get("degree") or request.current_user.get("degree") or "").strip(),
        "graduation_year": data.get("graduation_year") if data.get("graduation_year") not in ("", None) else None,
    }
    try:
        if student_profile["cgpa"] is not None:
            student_profile["cgpa"] = float(student_profile["cgpa"])
        if student_profile["active_backlogs"] is not None:
            student_profile["active_backlogs"] = int(student_profile["active_backlogs"])
        if student_profile["graduation_year"] is not None:
            student_profile["graduation_year"] = int(student_profile["graduation_year"])
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "cgpa, active_backlogs, and graduation_year must be numeric."}), 400

    resumes = ResumeModel.find_by_user(user_id)
    analysis = ResumeAnalysisModel.find_by_resume_id(str(resumes[0]["_id"])) if resumes else None
    resume_skills = analysis.get("technical_skills", []) if (analysis and analysis.get("validation_status") == "VALID_RESUME") else []

    parsed = PlacementService.parse_notice(notice_text)
    evaluation = PlacementService.evaluate_eligibility(parsed, student_profile, resume_skills)
    saved = PlacementDriveModel.insert(user_id, {"parsed_notice": parsed, "evaluation": evaluation})
    return jsonify({"success": True, "data": saved}), 201


@placement_bp.route("/drives", methods=["GET"])
@jwt_required
def list_placement_drives():
    user_id = str(request.current_user.get("_id"))
    drives = PlacementDriveModel.list_by_user(user_id, limit=25)
    return jsonify({"success": True, "data": {"drives": drives, "total": len(drives)}}), 200
