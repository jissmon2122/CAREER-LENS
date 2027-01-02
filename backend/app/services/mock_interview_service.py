"""
Module 5: AI Mock Interview & Employability Practice Evaluator
Feature 8: Communication & Workplace Readiness Coach

Honesty & Fairness Rules:
- Uses deterministic rubric evaluation when no LLM_API_KEY is configured (clearly labelled).
- Evaluates ONLY relevance, technical keywords, completeness, clarity, structure, and examples.
- NEVER evaluates accent, gender, appearance, or personal characteristics.
- All scores are explicitly practice feedback — NOT hiring probability.
"""

import os
import re
from typing import Dict, Any, List

QUESTION_BANK = {
    "technical": {
        "default": [
            {"id": "tech_1", "question": "Explain a technical problem you solved recently, the trade-offs you considered, and how you verified your solution.", "keywords": ["problem", "solution", "test", "trade-off", "result", "error", "data"]},
            {"id": "tech_2", "question": "How do you debug an issue when a feature works locally but fails in production?", "keywords": ["logs", "reproduce", "environment", "config", "error", "monitor", "test"]},
        ],
        "data_analyst": [
            {"id": "da_1", "question": "Explain the difference between INNER JOIN, LEFT JOIN, and a window function in SQL with a concrete example.", "keywords": ["join", "row", "null", "partition", "over", "group", "aggregate"]},
            {"id": "da_2", "question": "How would you clean a messy dataset containing duplicates, missing values, and inconsistent dates before building a Power BI dashboard?", "keywords": ["duplicate", "missing", "null", "format", "date", "outlier", "validate"]},
        ],
        "ai_engineer": [
            {"id": "ai_1", "question": "How do you prevent data leakage and overfitting when evaluating a machine learning or NLP model?", "keywords": ["split", "validation", "test", "overfitting", "regularization", "leakage", "metric"]},
            {"id": "ai_2", "question": "Compare TF-IDF against dense sentence embeddings (like Sentence-BERT) for matching resumes to roles.", "keywords": ["keyword", "semantic", "cosine", "vector", "synonym", "latency", "memory"]},
        ],
        "software_developer": [
            {"id": "sd_1", "question": "Design a REST API endpoint with authentication, input validation, pagination, and safe error handling.", "keywords": ["jwt", "status", "validate", "pagination", "error", "400", "401"]},
            {"id": "sd_2", "question": "Explain why indexing matters in a database and one trade-off of adding too many indexes.", "keywords": ["lookup", "scan", "write", "storage", "query", "latency", "b-tree"]},
        ],
    },
    "hr": [
        {"id": "hr_1", "question": "Tell me about yourself and why you are interested in this target role.", "keywords": ["project", "skill", "learn", "role", "goal", "built"]},
        {"id": "hr_2", "question": "Describe a situation where you disagreed with a teammate. How did you handle it professionally?", "keywords": ["listen", "discuss", "agree", "team", "feedback", "resolve", "outcome"]},
    ],
    "behavioural": [
        {"id": "beh_1", "question": "Tell me about a time you missed a deadline or made a mistake. What did you learn?", "keywords": ["situation", "task", "action", "result", "learned", "prevent", "fix"]},
    ],
    "project": [
        {"id": "proj_1", "question": "Walk me through your strongest project: goal, architecture, your exact contribution, and measurable impact.", "keywords": ["goal", "architecture", "built", "metric", "result", "challenge", "improved"]},
    ],
    "aptitude": [
        {"id": "apt_1", "question": "A query takes 12 seconds on 100k rows. Explain step-by-step how you would estimate and improve performance for 1M rows.", "keywords": ["index", "filter", "cache", "complexity", "limit", "measure", "profile"]},
    ],
}

_STRUCTURE_CUES = ("first", "second", "because", "therefore", "result", "situation", "action", "impact", "for example", "specifically", "measured")
_EXAMPLE_CUES = ("project", "built", "implemented", "example", "when", "during", "internship", "team", "dataset", "api", "query")


class MockInterviewService:
    @staticmethod
    def is_llm_configured() -> bool:
        return bool(os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY"))

    @classmethod
    def generate_questions(cls, role_id: str, category: str, resume_analysis: Dict[str, Any] = None, count: int = 3, difficulty: str = "intermediate") -> Dict[str, Any]:
        cat = (category or "technical").lower().strip()
        rid = (role_id or "software_developer").lower().strip()
        diff = (difficulty or "intermediate").lower().strip()
        if diff not in ("beginner", "intermediate", "advanced"):
            diff = "intermediate"
        questions: List[Dict[str, Any]] = []

        if cat == "technical":
            bank = list(QUESTION_BANK["technical"].get(rid, [])) + list(QUESTION_BANK["technical"]["default"])
            questions.extend(bank)
        elif cat == "mixed":
            questions.extend(QUESTION_BANK["technical"].get(rid, QUESTION_BANK["technical"]["default"])[:2])
            questions.extend(QUESTION_BANK["hr"][:1])
            questions.extend(QUESTION_BANK["behavioural"][:1])
        elif cat in QUESTION_BANK:
            questions.extend(QUESTION_BANK[cat])
        else:
            questions.extend(QUESTION_BANK["technical"].get(rid, QUESTION_BANK["technical"]["default"]))
            questions.extend(QUESTION_BANK["hr"])

        # Adjust prompt framing subtly by difficulty
        if diff == "beginner":
            questions.append({
                "id": "diff_beg_1",
                "question": "Explain one foundational concept from your primary programming language or SQL as if teaching a first-year student.",
                "keywords": ["example", "concept", "data", "result", "simple", "use"],
            })
        elif diff == "advanced":
            questions.append({
                "id": "diff_adv_1",
                "question": "Describe how you would identify a performance bottleneck, evaluate trade-offs between two fixes, and prevent regressions in production.",
                "keywords": ["profile", "latency", "trade-off", "cache", "index", "monitor", "test"],
            })

        # Personalize a project question using candidate's actual resume project (never fabricated)
        if resume_analysis and resume_analysis.get("projects"):
            first_proj = resume_analysis["projects"][0]
            title = str(first_proj.get("title") or "your project")[:80]
            questions.insert(0, {
                "id": "resume_proj_custom",
                "question": f"In your resume you listed '{title}'. What problem did it solve, what specific tools did you personally use, and what would you improve next?",
                "keywords": ["problem", "built", "tool", "test", "result", "improve", "data"],
                "personalized_from_resume": True,
            })

        return {
            "role_id": rid,
            "category": cat,
            "difficulty": diff,
            "evaluator_mode": "deterministic_rubric_fallback",
            "mode_notice": (
                "No LLM API key is configured; using transparent deterministic rubric evaluation."
                if not cls.is_llm_configured()
                else "External LLM key detected, but live LLM generation is not yet enabled; using transparent deterministic rubric evaluation."
            ),
            "questions": questions[:max(1, min(6, count))],
            "disclaimer": "Practice assessment feedback only — not a hiring probability or employer decision. Text/voice answers cannot reliably measure personality or true confidence.",
        }

    @classmethod
    def evaluate_answer(cls, question_text: str, answer_text: str, expected_keywords: List[str] = None) -> Dict[str, Any]:
        ans = (answer_text or "").strip()
        ans_low = ans.lower()
        words = ans.split()
        word_count = len(words)
        kws = [k.lower() for k in (expected_keywords or ["problem", "solution", "example", "result"])]

        # 1. Relevance / concept coverage (0-30)
        matched_kws = [k for k in kws if re.search(r"\b" + re.escape(k), ans_low)]
        relevance = round((len(matched_kws) / max(1, min(len(kws), 5))) * 30.0, 1)
        relevance = min(30.0, relevance)

        # 2. Completeness (0-25) based on substantive explanation length
        if word_count >= 60:
            completeness = 25.0
        elif word_count >= 35:
            completeness = 19.0
        elif word_count >= 15:
            completeness = 12.0
        elif word_count >= 5:
            completeness = 6.0
        else:
            completeness = 0.0

        # 3. Structure & clarity (0-25)
        struct_hits = sum(1 for c in _STRUCTURE_CUES if c in ans_low)
        sentence_count = max(1, len(re.findall(r"[.!?]+", ans)))
        structure = min(25.0, round(struct_hits * 5.0 + min(10.0, sentence_count * 3.0), 1))

        # 4. Concrete example / evidence (0-20)
        ex_hits = sum(1 for c in _EXAMPLE_CUES if c in ans_low)
        examples = min(20.0, round(ex_hits * 5.0, 1))

        total = round(min(100.0, relevance + completeness + structure + examples), 1)

        strengths = []
        weaknesses = []
        if relevance >= 18:
            strengths.append(f"Addressed key concepts: {', '.join(matched_kws[:4])}.")
        else:
            missing_sample = [k for k in kws if k not in matched_kws][:3]
            weaknesses.append(f"Cover core concepts more directly (e.g. {', '.join(missing_sample)}).")

        if completeness >= 19:
            strengths.append("Adequate explanation depth.")
        else:
            weaknesses.append("Answer is brief; aim for 40–100 focused words explaining reasoning and outcome.")

        if structure >= 15:
            strengths.append("Clear logical flow and structure.")
        else:
            weaknesses.append("Use STAR/structured signposting (Situation → Action → Result).")

        if examples >= 10:
            strengths.append("Included concrete project or practical example cues.")
        else:
            weaknesses.append("Add one specific project, query, or task example to make the answer credible.")

        missing_sample = [k for k in kws if k not in matched_kws][:2]
        if missing_sample:
            follow_up = f"Follow-up: Can you expand specifically on how '{missing_sample[0]}' applies in your solution and share one concrete outcome or metric?"
        elif examples < 10:
            follow_up = "Follow-up: Walk me through one real project or debugging example where you applied this approach."
        else:
            follow_up = "Follow-up: What edge case, scalability constraint, or failure mode would you address next?"

        return {
            "overall_score": total,
            "rubric": {
                "relevance_and_concepts": relevance,
                "completeness": completeness,
                "structure_and_clarity": structure,
                "concrete_examples": examples,
            },
            "word_count": word_count,
            "matched_concepts": matched_kws,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "follow_up_question": follow_up,
            "suggested_outline": "1) State the direct answer or context. 2) Explain the steps/trade-offs clearly. 3) Back it with a concrete example. 4) Share the measurable outcome or lesson learned.",
            "evaluator_mode": "deterministic_rubric_fallback",
            "fairness_notice": "Evaluates text content, structure, and technical clarity only — never accent, gender, or personal characteristics. Does not claim to measure personality or true confidence.",
            "disclaimer": "Practice feedback only — not a hiring probability.",
        }

    @classmethod
    def evaluate_communication(cls, mode: str, text: str) -> Dict[str, Any]:
        """Feature 8: Professional email, HR intro, GD contribution, or project explanation feedback."""
        clean = (text or "").strip()
        low = clean.lower()
        words = clean.split()
        wc = len(words)
        checks = []
        score = 0

        if mode == "email":
            has_greeting = any(g in low[:60] for g in ("dear ", "hello ", "hi "))
            has_purpose = wc >= 15
            has_closing = any(c in low[-80:] for c in ("regards", "sincerely", "thank you", "best,"))
            has_clear_ask = any(a in low for a in ("please", "could you", "would appreciate", "attached", "follow up", "interview"))
            checks = [
                {"criterion": "Professional greeting", "met": has_greeting},
                {"criterion": "Substantive body (≥15 words)", "met": has_purpose},
                {"criterion": "Clear request / call to action", "met": has_clear_ask},
                {"criterion": "Polite sign-off", "met": has_closing},
            ]
            score = sum(25 for c in checks if c["met"])
        else:
            # Project explanation / HR / Group discussion
            has_context = wc >= 20
            has_structure = any(s in low for s in _STRUCTURE_CUES)
            has_example = any(e in low for e in _EXAMPLE_CUES)
            concise = 20 <= wc <= 220
            checks = [
                {"criterion": "Sufficient context (≥20 words)", "met": has_context},
                {"criterion": "Logical structure cues", "met": has_structure},
                {"criterion": "Concrete example referenced", "met": has_example},
                {"criterion": "Focused length (20–220 words)", "met": concise},
            ]
            score = sum(25 for c in checks if c["met"])

        return {
            "mode": mode,
            "score": score,
            "word_count": wc,
            "checks": checks,
            "tips": [f"Improve: {c['criterion']}" for c in checks if not c["met"]] or ["Well structured written response."],
            "evaluator_mode": "deterministic_rubric_fallback",
            "fairness_notice": "Assesses structure and clarity of written content only — never accent or native-speaker status.",
        }
