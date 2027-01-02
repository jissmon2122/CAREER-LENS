"""Feature 3: SkillProof Verification Blueprint (/api/skillproof/*)."""

import os
import tempfile
from flask import Blueprint, jsonify, request
from app.routes.auth import jwt_required
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.skill_proof import CertificateSubmissionModel
from app.services.skill_proof_service import SkillProofService

skill_proof_bp = Blueprint("skill_proof", __name__, url_prefix="/api/skillproof")
_MAX_CERT_BYTES = 5 * 1024 * 1024


def _load_latest_analysis(user_id: str):
    resumes = ResumeModel.find_by_user(user_id)
    if not resumes:
        return {}
    doc = ResumeAnalysisModel.find_by_resume_id(str(resumes[0].get("_id")))
    if not doc or doc.get("validation_status") != "VALID_RESUME":
        return {}
    return ResumeAnalysisModel.to_json(doc)


@skill_proof_bp.route("/status", methods=["GET"])
@jwt_required
def get_skillproof_status():
    user_id = str(request.current_user.get("_id"))
    analysis = _load_latest_analysis(user_id)
    return jsonify({"success": True, "data": SkillProofService.build_unified_status(user_id, analysis)}), 200


@skill_proof_bp.route("/assessments", methods=["GET"])
@jwt_required
def list_skill_assessments():
    user_id = str(request.current_user.get("_id"))
    return jsonify({"success": True, "data": SkillProofService.list_assessments(user_id)}), 200


@skill_proof_bp.route("/assessments/<skill>/<level>", methods=["GET"])
@jwt_required
def get_assessment(skill, level):
    data = SkillProofService.get_assessment_questions(skill, level)
    if not data:
        return jsonify({"success": False, "message": "Assessment not found for that skill/level."}), 404
    return jsonify({"success": True, "data": data}), 200


@skill_proof_bp.route("/assessments/submit", methods=["POST"])
@jwt_required
def submit_assessment():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    skill = str(data.get("skill") or "").strip()
    level = str(data.get("level") or "").strip().lower()
    answers = data.get("answers")
    if not skill or not level or not isinstance(answers, dict):
        return jsonify({"success": False, "message": "skill, level, and answers dictionary are required."}), 400

    result = SkillProofService.grade_assessment(user_id, skill, level, answers)
    if not result:
        return jsonify({"success": False, "message": "Assessment not found for that skill/level."}), 404
    return jsonify({"success": True, "data": result}), 201


@skill_proof_bp.route("/certificates", methods=["GET"])
@jwt_required
def list_certificates():
    user_id = str(request.current_user.get("_id"))
    certs = CertificateSubmissionModel.list_by_user(user_id, limit=50)
    return jsonify({"success": True, "data": {"certificates": certs, "total": len(certs)}}), 200


@skill_proof_bp.route("/certificates", methods=["POST"])
@jwt_required
def submit_certificate():
    user_id = str(request.current_user.get("_id"))
    extracted_text = ""
    filename = ""

    if request.content_type and "multipart/form-data" in request.content_type.lower():
        title = str(request.form.get("title") or "").strip()
        issuer = str(request.form.get("issuer") or "").strip()
        raw_skills = str(request.form.get("skills") or "")
        skills = [s.strip() for s in raw_skills.split(",") if s.strip()]
        issue_date = str(request.form.get("issue_date") or "").strip()
        expiry_date = str(request.form.get("expiry_date") or "").strip()
        credential_id = str(request.form.get("credential_id") or "").strip()
        credential_url = str(request.form.get("credential_url") or "").strip()

        f = request.files.get("file")
        if f and f.filename:
            filename = os.path.basename(f.filename)
            ext = os.path.splitext(filename)[1].lower()
            if ext not in (".pdf", ".docx", ".txt"):
                return jsonify({"success": False, "message": "Allowed certificate file types: .pdf, .docx, .txt."}), 400
            raw = f.read(_MAX_CERT_BYTES + 1)
            if len(raw) > _MAX_CERT_BYTES:
                return jsonify({"success": False, "message": "Certificate file exceeds 5 MB limit."}), 413
            if ext == ".txt":
                extracted_text = raw.decode("utf-8", errors="ignore")[:8000]
            else:
                tmp_path = None
                try:
                    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tf:
                        tf.write(raw)
                        tmp_path = tf.name
                    if ext == ".pdf":
                        from app.services.pdf_service import PDFService
                        parsed = PDFService.extract_text(tmp_path)
                        extracted_text = (parsed.get("text") or "")[:8000]
                    elif ext == ".docx":
                        from app.services.docx_service import DocxService
                        parsed = DocxService.extract_text(tmp_path)
                        extracted_text = (parsed.get("text") or "")[:8000]
                finally:
                    if tmp_path and os.path.exists(tmp_path):
                        os.remove(tmp_path)
    else:
        data = request.get_json(silent=True) or {}
        title = str(data.get("title") or "").strip()
        issuer = str(data.get("issuer") or "").strip()
        raw_skills = data.get("skills") or []
        skills = [s.strip() for s in raw_skills.split(",") if s.strip()] if isinstance(raw_skills, str) else list(raw_skills)
        issue_date = str(data.get("issue_date") or "").strip()
        expiry_date = str(data.get("expiry_date") or "").strip()
        credential_id = str(data.get("credential_id") or "").strip()
        credential_url = str(data.get("credential_url") or "").strip()
        extracted_text = str(data.get("extracted_text") or "")[:8000]

    saved = SkillProofService.evaluate_certificate(
        user_id=user_id,
        title=title,
        issuer=issuer,
        skills=skills,
        issue_date=issue_date,
        expiry_date=expiry_date,
        credential_id=credential_id,
        credential_url=credential_url,
        extracted_text=extracted_text,
        filename=filename,
    )
    return jsonify({"success": True, "data": saved}), 201
