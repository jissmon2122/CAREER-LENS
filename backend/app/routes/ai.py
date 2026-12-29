from flask import Blueprint, request, jsonify
from app.routes.auth import jwt_required
from app.ai.embedding_service import embedding_service
from app.ai.semantic_matcher import semantic_matcher

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')

MAX_TEXT_LENGTH = 10000
MAX_SKILLS_COUNT = 100

@ai_bp.route('/status', methods=['GET'])
def ai_status():
    """Check AI / NLP model status."""
    return jsonify({
        "success": True,
        "data": {
            "ai_available": embedding_service.is_available(),
            "model_name": embedding_service._model_name,
            "device": "cpu"
        }
    }), 200

@ai_bp.route('/semantic-match', methods=['POST'])
@jwt_required
def compute_semantic_match():
    """
    Protected endpoint to compute AI semantic similarity and skill categorization.
    Expects JSON body:
    {
      "resume_text": "...",
      "job_description": "...",
      "candidate_skills": ["Python", "Flask", ...],
      "job_skills": ["Python", "PyTorch", ...]
    }
    """
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"success": False, "message": "Invalid JSON payload.", "error": "VALIDATION_ERROR"}), 400

    resume_text = data.get('resume_text', '')
    job_description = data.get('job_description', '')
    candidate_skills = data.get('candidate_skills', [])
    job_skills = data.get('job_skills', [])

    if not isinstance(resume_text, str) or not isinstance(job_description, str):
        return jsonify({"success": False, "message": "resume_text and job_description must be strings.", "error": "VALIDATION_ERROR"}), 400
    if len(resume_text) > MAX_TEXT_LENGTH or len(job_description) > MAX_TEXT_LENGTH:
        return jsonify({"success": False, "message": f"Text inputs must not exceed {MAX_TEXT_LENGTH} characters.", "error": "PAYLOAD_TOO_LARGE"}), 400
    if not isinstance(candidate_skills, list) or not isinstance(job_skills, list):
        return jsonify({"success": False, "message": "candidate_skills and job_skills must be lists.", "error": "VALIDATION_ERROR"}), 400
    if len(candidate_skills) > MAX_SKILLS_COUNT or len(job_skills) > MAX_SKILLS_COUNT:
        return jsonify({"success": False, "message": f"Skill lists must not exceed {MAX_SKILLS_COUNT} items.", "error": "PAYLOAD_TOO_LARGE"}), 400

    candidate_skills = [str(s)[:100] for s in candidate_skills]
    job_skills = [str(s)[:100] for s in job_skills]

    result = semantic_matcher.compute_semantic_match(
        resume_text=resume_text,
        job_description=job_description,
        candidate_skills=candidate_skills,
        job_skills=job_skills
    )

    return jsonify({
        "success": True,
        "data": result
    }), 200
