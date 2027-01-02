"""
Owner-scoped MongoDB persistence models for Feature 3: SkillProof Verification Engine.
Collections:
- skill_verifications (one document per user_id + skill_key)
- certificate_submissions (uploaded/submitted certificates + expiry/suspicion flags)
- skill_assessment_attempts (server-graded internal SkillProof quiz attempts)
"""

from app.models.phase2_collections import BaseUserCollection


class SkillVerificationModel(BaseUserCollection):
    COLLECTION_NAME = "skill_verifications"
    _mem = []


class CertificateSubmissionModel(BaseUserCollection):
    COLLECTION_NAME = "certificate_submissions"
    _mem = []


class SkillAssessmentAttemptModel(BaseUserCollection):
    COLLECTION_NAME = "skill_assessment_attempts"
    _mem = []
