"""
Features 5 (Applications), 6 (Daily Missions), 7 (Skill Drift),
9 (Peer Benchmarking), 10 (Opportunity Agent), and CareerLens AI Mentor Blueprint.
"""
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from app.routes.auth import jwt_required
from app.models.resume import ResumeModel
from app.models.resume_analysis import ResumeAnalysisModel
from app.models.learning_progress import LearningProgressModel, AssessmentModel
from app.models.job import JobModel
from app.models.phase2_collections import (
    ApplicationModel,
    DailyMissionModel,
    NotificationModel,
    ChatHistoryModel,
    InterviewAnswerModel,
)
from app.services.career_ops_service import CareerOpsService
from app.services.career_recommendation_service import CareerRecommendationService
from app.services.adaptive_roadmap_service import AdaptiveRoadmapService

career_ops_bp = Blueprint("career_ops", __name__, url_prefix="/api")
ALLOWED_STAGES = {"applied", "assessment", "interview", "offer", "rejected", "withdrawn"}
ALLOWED_OUTCOMES = {"pending", "selected", "rejected", "no_response", "withdrawn"}


def _get_analysis(user_id):
    resumes = ResumeModel.find_by_user(user_id)
    if not resumes:
        return {}
    doc = ResumeAnalysisModel.find_by_resume_id(str(resumes[0]["_id"]))
    if not doc or doc.get("validation_status") != "VALID_RESUME":
        return {}
    return ResumeAnalysisModel.to_json(doc)


# --- Feature 5: Application Analyzer ---
@career_ops_bp.route("/applications", methods=["GET"])
@jwt_required
def list_applications():
    user_id = str(request.current_user.get("_id"))
    apps = ApplicationModel.list_by_user(user_id, limit=100)
    summary = CareerOpsService.analyze_applications(apps)
    return jsonify({"success": True, "data": {"applications": apps, "analytics": summary}}), 200


@career_ops_bp.route("/applications", methods=["POST"])
@jwt_required
def add_application():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    company = str(data.get("company") or "").strip()
    role = str(data.get("role") or "").strip()
    if not company or not role:
        return jsonify({"success": False, "message": "company and role are required."}), 400
    stage = str(data.get("stage") or "applied").strip().lower()
    outcome = str(data.get("outcome") or "pending").strip().lower()
    if stage not in ALLOWED_STAGES:
        return jsonify({"success": False, "message": f"Invalid stage. Allowed: {', '.join(sorted(ALLOWED_STAGES))}"}), 400
    if outcome not in ALLOWED_OUTCOMES:
        return jsonify({"success": False, "message": f"Invalid outcome. Allowed: {', '.join(sorted(ALLOWED_OUTCOMES))}"}), 400

    saved = ApplicationModel.insert(user_id, {
        "company": company[:100],
        "role": role[:100],
        "application_date": str(data.get("application_date") or datetime.now(timezone.utc).date().isoformat())[:20],
        "resume_version": str(data.get("resume_version") or "latest")[:60],
        "stage": stage,
        "outcome": outcome,
        "employer_feedback": str(data.get("employer_feedback") or "")[:1000],
        "interview_notes": str(data.get("interview_notes") or "")[:1000],
    })
    return jsonify({"success": True, "data": saved}), 201


@career_ops_bp.route("/applications/<app_id>", methods=["DELETE"])
@jwt_required
def delete_application(app_id):
    user_id = str(request.current_user.get("_id"))
    ok = ApplicationModel.delete_by_user(user_id, app_id)
    if not ok:
        return jsonify({"success": False, "message": "Application not found."}), 404
    return jsonify({"success": True, "message": "Application deleted."}), 200


# --- Feature 6: Adaptive Daily Career Missions ---
@career_ops_bp.route("/missions/today", methods=["GET"])
@jwt_required
def get_daily_missions():
    user_id = str(request.current_user.get("_id"))
    analysis = _get_analysis(user_id)
    recs = CareerRecommendationService.recommend(analysis or {"technical_skills": []}, method="hybrid", top_k=1)["recommendations"]
    target_skills = (recs[0].get("recommended_skills") if recs else None) or ["SQL", "Python", "Git"]
    assessments = AssessmentModel.get_user_assessments(user_id)
    logs = DailyMissionModel.list_by_user(user_id, limit=60)
    completed_ids = {l.get("mission_id") for l in logs if l.get("completed")}
    completed_dates = [l.get("completed_date", "") for l in logs if l.get("completed")]

    plan = CareerOpsService.generate_daily_missions(target_skills, assessments, completed_dates)
    for m in plan["missions"]:
        m["completed"] = m["id"] in completed_ids
    return jsonify({"success": True, "data": plan}), 200


@career_ops_bp.route("/missions/complete", methods=["POST"])
@jwt_required
def complete_daily_mission():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    mission_id = str(data.get("mission_id") or "").strip()
    if not mission_id:
        return jsonify({"success": False, "message": "mission_id is required."}), 400
    saved = DailyMissionModel.upsert_by_user_key(
        user_id,
        {"mission_id": mission_id},
        {"completed": True, "completed_date": datetime.now(timezone.utc).date().isoformat()},
    )
    return jsonify({"success": True, "data": saved}), 200


# --- Feature 7: Skill Drift Detector ---
@career_ops_bp.route("/skill-drift", methods=["GET"])
@jwt_required
def get_skill_drift():
    user_id = str(request.current_user.get("_id"))
    analysis = _get_analysis(user_id)
    coll = JobModel.get_collection()
    if coll is None:
        return jsonify({
            "success": True,
            "data": {"status": "INSUFFICIENT_DATA", "message": "Database offline; cannot compute real skill drift.", "growing": [], "declining": [], "roadmap_alerts": []},
        }), 200
    jobs = list(coll.find({}, {"posted_at": 1, "posted_date": 1, "first_seen_at": 1, "required_skills": 1, "skills": 1}).limit(6000))
    return jsonify({"success": True, "data": CareerOpsService.compute_skill_drift(jobs, analysis.get("technical_skills", []))}), 200


# --- Feature 9: Anonymous Peer Benchmarking (cohort >= 10) ---
@career_ops_bp.route("/benchmarking", methods=["GET"])
@jwt_required
def get_peer_benchmarking():
    user_id = str(request.current_user.get("_id"))
    coll = AssessmentModel.get_collection()
    user_assessments = AssessmentModel.get_user_assessments(user_id)
    user_avg = (sum(a["score"] for a in user_assessments) / len(user_assessments)) if user_assessments else 0.0

    cohort_scores = []
    if coll is not None:
        pipeline = [{"$group": {"_id": "$user_id", "avg_score": {"$avg": "$score"}}}]
        for row in coll.aggregate(pipeline):
            if row.get("avg_score") is not None:
                cohort_scores.append(float(row["avg_score"]))
    else:
        by_user = {}
        for a in AssessmentModel._mem if hasattr(AssessmentModel, "_mem") else AssessmentModel._in_memory_store:
            by_user.setdefault(a.get("user_id"), []).append(float(a.get("score", 0)))
        cohort_scores = [sum(v) / len(v) for v in by_user.values() if v]

    res = CareerOpsService.compute_peer_benchmark(cohort_scores, user_avg, "All Practice Assessment Participants")
    return jsonify({"success": True, "data": res}), 200


# --- Feature 10: Proactive Opportunity Agent (never auto-applies) ---
@career_ops_bp.route("/opportunity-agent/feed", methods=["GET"])
@jwt_required
def opportunity_agent_feed():
    user_id = str(request.current_user.get("_id"))
    analysis = _get_analysis(user_id)
    cand_skills = {str(s).lower() for s in analysis.get("technical_skills", [])}
    recs = CareerRecommendationService.recommend(analysis or {"technical_skills": []}, method="hybrid", top_k=1)["recommendations"]
    target_title = recs[0]["title"] if recs else (request.current_user.get("preferred_job_role") or "Software Developer")

    from app.services.job_service import JobService
    jobs = JobService.find_verified_jobs(target_role=target_title, keyword=target_title, limit=10)
    opportunities = []
    for j in jobs:
        req = j.get("required_skills") or []
        matched = [s for s in req if str(s).lower() in cand_skills]
        missing = [s for s in req if str(s).lower() not in cand_skills]
        opportunities.append({
            "job_id": j.get("job_id") or j.get("id"),
            "title": j.get("title") or j.get("job_title"),
            "company": j.get("company"),
            "location": j.get("location"),
            "source": j.get("provider") or j.get("source") or "Verified Database Store",
            "collected_at": j.get("posted_at") or j.get("posted_date") or "",
            "application_url": j.get("application_url") or "",
            "matched_skills": matched,
            "missing_skills": missing,
            "summary": (
                f"Matched {len(matched)} skill(s) ({', '.join(matched[:3]) or 'none listed'})."
                + (f" Consider reviewing: {', '.join(missing[:3])}." if missing else "")
            ),
            "requires_user_approval": True,
        })

    return jsonify({
        "success": True,
        "data": {
            "target_role_queried": target_title,
            "opportunities": opportunities,
            "auto_apply_notice": "CareerLens never applies to jobs or shares your resume without your explicit action.",
        },
    }), 200


# --- CareerLens AI Personal Career Mentor ---
@career_ops_bp.route("/mentor/chat", methods=["POST"])
@jwt_required
def mentor_chat():
    user_id = str(request.current_user.get("_id"))
    data = request.get_json(silent=True) or {}
    message = str(data.get("message") or "").strip()
    if not message:
        return jsonify({"success": False, "message": "message is required."}), 400
    if len(message) > 2000:
        return jsonify({"success": False, "message": "message must not exceed 2000 characters."}), 400

    analysis = _get_analysis(user_id)
    top_recs = CareerRecommendationService.recommend(analysis or {"technical_skills": []}, method="hybrid", top_k=3)["recommendations"]
    target_role = top_recs[0]["role_id"] if top_recs else "software_developer"
    progress = LearningProgressModel.get_user_progress(user_id)
    assessments = AssessmentModel.get_user_assessments(user_id)
    roadmap = AdaptiveRoadmapService.generate_roadmap(target_role, analysis.get("technical_skills", []), progress, assessments)
    interviews = InterviewAnswerModel.list_by_user(user_id, limit=50)
    int_scores = [float(i.get("overall_score", 0)) for i in interviews if i.get("overall_score") is not None]
    apps = ApplicationModel.list_by_user(user_id, limit=50)

    context = {
        "resume_skills": analysis.get("technical_skills", []),
        "top_roles": top_recs,
        "roadmap_summary": roadmap["summary"] if roadmap else {},
        "interview_avg": round(sum(int_scores) / len(int_scores), 1) if int_scores else None,
        "applications_count": len(apps),
    }

    reply_obj = CareerOpsService.build_mentor_response(message, context)
    ChatHistoryModel.insert(user_id, {"user_message": message, "assistant_reply": reply_obj["reply"], "mode": reply_obj["mode"]})
    return jsonify({"success": True, "data": reply_obj}), 200


@career_ops_bp.route("/mentor/history", methods=["GET"])
@jwt_required
def mentor_history():
    user_id = str(request.current_user.get("_id"))
    history = ChatHistoryModel.list_by_user(user_id, limit=30)
    history.reverse()
    return jsonify({"success": True, "data": {"history": history}}), 200


# --- Feature 10 (Centralized): Personal Career Progress Tracker ---
@career_ops_bp.route("/progress/overview", methods=["GET"])
@jwt_required
def get_progress_overview():
    user_id = str(request.current_user.get("_id"))
    from app.services.skill_proof_service import SkillProofService
    from app.services.career_twin_service import CareerTwinService
    from app.models.skill_proof import CertificateSubmissionModel, SkillAssessmentAttemptModel

    analysis = _get_analysis(user_id)
    sp = SkillProofService.build_unified_status(user_id, analysis)
    progress = LearningProgressModel.get_user_progress(user_id)
    assessments = AssessmentModel.get_user_assessments(user_id)
    sp_attempts = SkillAssessmentAttemptModel.list_by_user(user_id, limit=50)
    certs = CertificateSubmissionModel.list_by_user(user_id, limit=50)
    interviews = InterviewAnswerModel.list_by_user(user_id, limit=50)
    apps = ApplicationModel.list_by_user(user_id, limit=100)

    top_recs = CareerRecommendationService.recommend(analysis or {"technical_skills": []}, method="hybrid", top_k=1)["recommendations"]
    target_role = top_recs[0]["role_id"] if top_recs else "software_developer"
    readiness = CareerTwinService.build_employability_summary(
        analysis, progress, assessments, interviews, apps,
        target_role_id=target_role,
        skillproof_summary=sp.get("summary"),
    )

    # Reverse chronological interview scores for trend chart
    interview_trend = [
        {"label": f"Q{idx + 1}", "score": float(a.get("overall_score", 0)), "date": str(a.get("created_at", ""))[:10]}
        for idx, a in enumerate(reversed(interviews[:12]))
    ]
    assessment_trend = [
        {"label": f"{a.get('skill', '')[:6]} ({str(a.get('level', ''))[:3]})", "score": float(a.get("score_pct", 0)), "date": str(a.get("created_at", ""))[:10]}
        for a in reversed(sp_attempts[:12])
    ]

    completed_roadmap = [p for p in progress if p.get("status") == "completed"]

    return jsonify({
        "success": True,
        "data": {
            "target_role": top_recs[0]["title"] if top_recs else "Software Developer",
            "readiness_score": readiness["composite_practice_readiness"],
            "readiness_components": readiness["components"],
            "disclaimer": readiness["disclaimer"],
            "counts": {
                "resume_skills": len(analysis.get("technical_skills", [])),
                "verified_skills": sp["summary"]["verified_count"],
                "partially_verified_skills": sp["summary"]["partially_verified_count"],
                "completed_roadmap_skills": len(completed_roadmap),
                "skillproof_assessments_taken": len(sp_attempts),
                "certificates_submitted": len(certs),
                "mock_interview_answers": len(interviews),
                "job_applications": len(apps),
            },
            "verified_coverage_pct": sp["summary"]["verified_coverage_pct"],
            "status_distribution": sp["summary"]["by_status"],
            "interview_trend": interview_trend,
            "assessment_trend": assessment_trend,
            "recommended_next_focus": readiness["recommended_next_focus"],
        },
    }), 200
