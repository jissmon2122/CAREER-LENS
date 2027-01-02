"""Module 5 (Mock Interview) & Feature 8 (Communication Coach) Blueprint."""
from flask import Blueprint, jsonify, request
from app.routes.auth import jwt_required
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.phase2_collections import InterviewSessionModel, InterviewAnswerModel
from app.services.mock_interview_service import MockInterviewService

interview_bp = Blueprint("interview", __name__, url_prefix="/api/interview")


@interview_bp.route("/sessions", methods=["POST"])
@jwt_required
def create_session():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    role_id = str(data.get("role_id") or "software_developer").strip()
    category = str(data.get("category") or "technical").strip().lower()
    difficulty = str(data.get("difficulty") or "intermediate").strip().lower()
    count = int(data.get("count") or 3) if str(data.get("count") or "3").isdigit() else 3

    resumes = ResumeModel.find_by_user(user_id)
    analysis = ResumeAnalysisModel.find_by_resume_id(str(resumes[0]["_id"])) if resumes else None
    gen = MockInterviewService.generate_questions(role_id, category, analysis, count=count, difficulty=difficulty)
    session = InterviewSessionModel.insert(user_id, gen)
    return jsonify({"success": True, "data": session}), 201


@interview_bp.route("/answer", methods=["POST"])
@jwt_required
def submit_answer():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    question = str(data.get("question") or "").strip()
    answer = str(data.get("answer") or "").strip()
    keywords = data.get("keywords") if isinstance(data.get("keywords"), list) else None
    session_id = str(data.get("session_id") or "")

    if not question or not answer:
        return jsonify({"success": False, "message": "Both question and answer are required."}), 400
    if len(answer) > 5000:
        return jsonify({"success": False, "message": "Answer exceeds maximum length (5000 chars)."}), 400

    evaluation = MockInterviewService.evaluate_answer(question, answer, keywords)
    saved = InterviewAnswerModel.insert(user_id, {
        "session_id": session_id,
        "question": question[:400],
        "answer": answer[:5000],
        **evaluation,
    })
    return jsonify({"success": True, "data": saved}), 201


@interview_bp.route("/history", methods=["GET"])
@jwt_required
def get_history():
    user_id = str(request.current_user.get("_id"))
    sessions = InterviewSessionModel.list_by_user(user_id, limit=20)
    answers = InterviewAnswerModel.list_by_user(user_id, limit=50)
    return jsonify({"success": True, "data": {"sessions": sessions, "answers": answers}}), 200


@interview_bp.route("/communication-feedback", methods=["POST"])
@jwt_required
def communication_feedback():
    data = request.get_json(silent=True) or {}
    mode = str(data.get("mode") or "project_explanation").strip().lower()
    text = str(data.get("text") or "").strip()
    if not text:
        return jsonify({"success": False, "message": "Please enter text to receive feedback."}), 400
    if len(text) > 5000:
        return jsonify({"success": False, "message": "Text exceeds maximum length (5000 chars)."}), 400
    return jsonify({"success": True, "data": MockInterviewService.evaluate_communication(mode, text)}), 200
