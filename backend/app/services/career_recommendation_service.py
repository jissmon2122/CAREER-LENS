"""
Multi-Career Recommendation Engine for CareerLens 2.0 (Module 2).

Compares 5 scoring methods on the same candidate resume & canonical role catalog:
1. TF-IDF cosine similarity (scikit-learn)
2. BM25 (pure Python Okapi BM25, k1=1.5, b=0.75)
3. Role-weighted skill overlap (differentiator skills > core skills > preferred skills;
   generic shared skills alone cannot promote an unrelated role above the true role)
4. Sentence-BERT cosine similarity (uses singleton embedding_service when ready;
   never blocks or loads synchronously during API requests)
5. Weighted hybrid blend (re-normalized cleanly when Sentence-BERT is unavailable)

Honesty rules:
- Every score includes a structured numeric breakdown & human-readable reasons.
- Every resume evidence quote comes verbatim from Module 1's skill_evidence.
- Never fabricates qualifications, skills, projects, or hiring probability.
"""

import json
import math
import os
import re
from collections import Counter
from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.embedding_service import embedding_service

SUPPORTED_METHODS = ("hybrid", "skill_overlap", "tfidf", "bm25", "sbert")

# Skills so ubiquitous across tech roles that alone they must NOT dominate ranking
_GENERIC_SHARED_SKILLS = {"python", "git", "github", "sql", "communication", "teamwork", "problem solving", "leadership", "linux"}

_ROLES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "career_roles.json")
_TOKEN_RE = re.compile(r"[a-zA-Z0-9\+\#\.]{2,}")


def _tokenize(text: str) -> List[str]:
    return [tok.lower() for tok in _TOKEN_RE.findall(text or "")]


def _build_role_document(role: Dict[str, Any]) -> str:
    """Build rich role text representation emphasizing differentiator & core skills."""
    diff = role.get("differentiator_skills", [])
    core = role.get("core_skills", [])
    pref = role.get("preferred_skills", [])
    # Repeat differentiator terms so lexical rankers reflect role-defining competencies
    parts = [
        role.get("title", ""),
        role.get("domain", ""),
        role.get("description", ""),
        " ".join(diff),
        " ".join(diff),
        " ".join(core),
        " ".join(pref),
        role.get("required_qualifications", ""),
    ]
    return " ".join(parts)


class CareerRecommendationService:
    _roles_cache: Optional[List[Dict[str, Any]]] = None

    @classmethod
    def get_roles(cls) -> List[Dict[str, Any]]:
        if cls._roles_cache is None:
            with open(_ROLES_PATH, "r", encoding="utf-8") as f:
                cls._roles_cache = json.load(f)
        return cls._roles_cache

    @classmethod
    def _build_resume_text(cls, resume_analysis: Dict[str, Any]) -> str:
        raw_text = resume_analysis.get("raw_text") or ""
        tech = " ".join(resume_analysis.get("technical_skills") or [])
        soft = " ".join(resume_analysis.get("soft_skills") or [])
        if raw_text.strip():
            # Include raw text plus extracted normalized skills for alias coverage
            return f"{raw_text[:4000]} {tech} {soft}".strip()
        return f"{tech} {soft}".strip()

    @classmethod
    def _score_tfidf(cls, resume_text: str, role_docs: List[str]) -> List[float]:
        if not resume_text.strip() or not role_docs:
            return [0.0] * len(role_docs)
        try:
            vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
            matrix = vec.fit_transform([resume_text] + role_docs)
            sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
            return [round(float(max(0.0, min(1.0, s))) * 100.0, 2) for s in sims]
        except Exception:
            return [0.0] * len(role_docs)

    @classmethod
    def _score_bm25(cls, resume_text: str, role_docs: List[str], k1: float = 1.5, b: float = 0.75) -> List[float]:
        """Okapi BM25 over canonical role documents using resume tokens as query."""
        query_tokens = _tokenize(resume_text)
        if not query_tokens or not role_docs:
            return [0.0] * len(role_docs)

        # Deduplicate noisy repeated tokens softly (cap term occurrence in query at 3)
        q_counts = Counter(query_tokens)
        docs_tokens = [_tokenize(d) for d in role_docs]
        doc_lens = [len(dt) for dt in docs_tokens]
        avgdl = sum(doc_lens) / max(1, len(doc_lens))
        N = len(docs_tokens)

        df = Counter()
        for dt in docs_tokens:
            for term in set(dt):
                df[term] += 1

        raw_scores = []
        for dt, dl in zip(docs_tokens, doc_lens):
            tf_map = Counter(dt)
            score = 0.0
            for term, qf in q_counts.items():
                f = tf_map.get(term, 0)
                if f == 0:
                    continue
                n_qi = df.get(term, 0)
                idf = math.log(1.0 + (N - n_qi + 0.5) / (n_qi + 0.5))
                denom = f + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
                score += min(3, qf) * idf * ((f * (k1 + 1.0)) / max(1e-9, denom))
            raw_scores.append(score)

        max_s = max(raw_scores) if raw_scores else 0.0
        if max_s <= 0.0:
            return [0.0] * len(role_docs)
        return [round((s / max_s) * 100.0, 2) for s in raw_scores]

    @classmethod
    def _score_sbert(cls, resume_text: str, role_docs: List[str]) -> tuple:
        """Compute Sentence-BERT cosine similarity if model is already loaded in RAM."""
        if not getattr(embedding_service, "is_ready", lambda: False)():
            return None, False

        res_emb = embedding_service.get_embedding(resume_text[:1500])
        if res_emb is None:
            return None, False
        role_embs = embedding_service.get_embeddings_batch([d[:1000] for d in role_docs])
        scores = []
        for r_emb in role_embs:
            if r_emb is None:
                scores.append(0.0)
            else:
                sim = embedding_service.cosine_similarity(res_emb, r_emb)
                scores.append(round(float(max(0.0, min(1.0, sim))) * 100.0, 2))
        return scores, True

    @classmethod
    def _score_weighted_skill_overlap(cls, cand_skills_lower: set, role: Dict[str, Any]) -> Dict[str, Any]:
        """
        Role-importance-weighted skill overlap.
        Differentiator skills weigh 2.5x; generic shared skills (e.g. Python alone) weigh 0.6x
        so an AI Engineer resume isn't ranked as a Data Analyst just for listing Python.
        """
        diff_set = {s.lower(): s for s in role.get("differentiator_skills", [])}
        core_set = {s.lower(): s for s in role.get("core_skills", [])}
        pref_set = {s.lower(): s for s in role.get("preferred_skills", [])}
        trans_set = {s.lower(): s for s in role.get("transferable_skills", [])}

        # Build unified weighted requirement table (highest weight wins per skill)
        weights: Dict[str, float] = {}
        display_names: Dict[str, str] = {}
        for sk_l, disp in pref_set.items():
            weights[sk_l] = 0.75
            display_names[sk_l] = disp
        for sk_l, disp in core_set.items():
            w = 0.6 if sk_l in _GENERIC_SHARED_SKILLS else 1.5
            weights[sk_l] = max(weights.get(sk_l, 0.0), w)
            display_names[sk_l] = disp
        for sk_l, disp in diff_set.items():
            w = 0.8 if sk_l in _GENERIC_SHARED_SKILLS else 2.5
            weights[sk_l] = max(weights.get(sk_l, 0.0), w)
            display_names[sk_l] = disp

        total_weight = sum(weights.values()) or 1.0
        matched_weight = sum(w for sk_l, w in weights.items() if sk_l in cand_skills_lower)
        score = (matched_weight / total_weight) * 100.0

        # Penalty guard: if zero non-generic differentiator skills match, cap overlap contribution
        non_generic_diffs = [sk_l for sk_l in diff_set if sk_l not in _GENERIC_SHARED_SKILLS]
        matched_non_generic_diffs = [sk_l for sk_l in non_generic_diffs if sk_l in cand_skills_lower]
        if non_generic_diffs and len(matched_non_generic_diffs) == 0:
            score *= 0.45

        matched = sorted([display_names[sk_l] for sk_l in weights if sk_l in cand_skills_lower])
        missing_diff = sorted([display_names[sk_l] for sk_l in diff_set if sk_l not in cand_skills_lower])
        missing_core = sorted([
            display_names[sk_l] for sk_l in core_set
            if sk_l not in cand_skills_lower and sk_l not in diff_set
        ])
        missing_pref = sorted([
            display_names[sk_l] for sk_l in pref_set
            if sk_l not in cand_skills_lower and sk_l not in core_set and sk_l not in diff_set
        ])
        missing = missing_diff + missing_core + missing_pref

        matched_set_l = {m.lower() for m in matched}
        transferable = sorted([
            disp for sk_l, disp in trans_set.items()
            if sk_l in cand_skills_lower and sk_l not in diff_set
        ])
        # Keep transferable distinct from non-generic matched role skills where possible
        transferable = [t for t in transferable if t.lower() in matched_set_l or t.lower() in cand_skills_lower]

        return {
            "score": round(max(0.0, min(100.0, score)), 2),
            "matched_skills": matched,
            "missing_skills": missing,
            "recommended_skills": (missing_diff + missing_core)[:5],
            "transferable_skills": transferable,
            "matched_differentiators": sorted([diff_set[k] for k in matched_non_generic_diffs]),
        }

    @classmethod
    def _extract_evidence_for_role(cls, matched_skills: List[str], resume_analysis: Dict[str, Any]) -> List[Dict[str, str]]:
        """Pull verbatim resume evidence sentences from Module 1 analysis for matched skills."""
        ev_index = {}
        for item in resume_analysis.get("skill_evidence") or []:
            sk_l = str(item.get("skill", "")).lower().strip()
            entries = item.get("evidence") or []
            if sk_l and entries:
                ev_index[sk_l] = {
                    "skill": item.get("skill"),
                    "section": entries[0].get("section", "resume"),
                    "sentence": entries[0].get("evidence_sentence", ""),
                }

        results = []
        for sk in matched_skills:
            found = ev_index.get(sk.lower())
            if found and found["sentence"]:
                results.append(found)
            if len(results) >= 6:
                break
        return results

    @classmethod
    def _find_relevant_projects(cls, matched_skills: List[str], resume_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        projects = resume_analysis.get("projects") or []
        if not projects or not matched_skills:
            return []
        matched_lower = [m.lower() for m in matched_skills]
        relevant = []
        for p in projects:
            desc = f"{p.get('title', '')} {p.get('description', '')}".lower()
            hits = [m for m in matched_skills if re.search(r"(?<![a-zA-Z0-9])" + re.escape(m) + r"(?![a-zA-Z0-9])", desc, re.IGNORECASE)]
            if hits:
                relevant.append({
                    "title": p.get("title", "Project"),
                    "description": p.get("description", ""),
                    "matched_skills": hits,
                })
        return relevant[:3]

    @classmethod
    def recommend(
        cls,
        resume_analysis: Dict[str, Any],
        method: str = "hybrid",
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """Rank all canonical roles and return top_k recommendations with full comparison."""
        selected_method = (method or "hybrid").lower().strip()
        if selected_method not in SUPPORTED_METHODS:
            selected_method = "hybrid"

        roles = cls.get_roles()
        role_docs = [_build_role_document(r) for r in roles]
        resume_text = cls._build_resume_text(resume_analysis)

        cand_skills_list = list(resume_analysis.get("technical_skills") or []) + list(resume_analysis.get("soft_skills") or [])
        cand_skills_lower = {str(s).lower().strip() for s in cand_skills_list if str(s).strip()}

        tfidf_scores = cls._score_tfidf(resume_text, role_docs)
        bm25_scores = cls._score_bm25(resume_text, role_docs)
        sbert_scores, sbert_available = cls._score_sbert(resume_text, role_docs)

        # Configure weights (re-normalize cleanly when SBERT isn't loaded in memory)
        if sbert_available:
            hybrid_weights = {"skill_overlap": 0.45, "tfidf": 0.25, "bm25": 0.15, "sbert": 0.15}
        else:
            hybrid_weights = {"skill_overlap": 0.53, "tfidf": 0.29, "bm25": 0.18, "sbert": 0.0}

        all_ranked = []
        for idx, role in enumerate(roles):
            ov = cls._score_weighted_skill_overlap(cand_skills_lower, role)
            t_sc = tfidf_scores[idx]
            b_sc = bm25_scores[idx]
            s_sc = sbert_scores[idx] if (sbert_available and sbert_scores is not None) else None

            hybrid_sc = (
                hybrid_weights["skill_overlap"] * ov["score"]
                + hybrid_weights["tfidf"] * t_sc
                + hybrid_weights["bm25"] * b_sc
                + (hybrid_weights["sbert"] * s_sc if s_sc is not None else 0.0)
            )
            hybrid_sc = round(max(0.0, min(100.0, hybrid_sc)), 2)

            method_score_map = {
                "hybrid": hybrid_sc,
                "skill_overlap": ov["score"],
                "tfidf": t_sc,
                "bm25": b_sc,
                "sbert": s_sc if s_sc is not None else hybrid_sc,
            }
            active_score = method_score_map[selected_method]

            evidence = cls._extract_evidence_for_role(ov["matched_skills"], resume_analysis)
            rel_projects = cls._find_relevant_projects(ov["matched_skills"], resume_analysis)

            reasons = []
            if ov["matched_differentiators"]:
                reasons.append(
                    f"Strong role-specific skill alignment: {', '.join(ov['matched_differentiators'][:4])}."
                )
            elif ov["matched_skills"]:
                reasons.append(
                    f"Only generic/supporting skills matched ({', '.join(ov['matched_skills'][:3])}); lacks core differentiators for this role."
                )
            else:
                reasons.append("No direct role skills were detected in the uploaded resume.")

            if ov["recommended_skills"]:
                reasons.append(f"Highest-impact missing skills to learn next: {', '.join(ov['recommended_skills'][:3])}.")
            if evidence:
                reasons.append(f"{len(evidence)} supporting sentence(s) traced directly to your resume.")

            all_ranked.append({
                "role_id": role["role_id"],
                "title": role["title"],
                "domain": role["domain"],
                "description": role["description"],
                "compatibility_score": active_score,
                "score_breakdown": {
                    "skill_overlap": ov["score"],
                    "tfidf": t_sc,
                    "bm25": b_sc,
                    "sbert": s_sc,
                    "hybrid": hybrid_sc,
                    "weights_used": hybrid_weights,
                    "algorithm": selected_method,
                },
                "matched_skills": ov["matched_skills"],
                "matched_differentiators": ov["matched_differentiators"],
                "missing_skills": ov["missing_skills"],
                "recommended_skills": ov["recommended_skills"],
                "transferable_skills": ov["transferable_skills"],
                "required_qualifications": role["required_qualifications"],
                "relevant_projects": rel_projects,
                "resume_evidence": evidence,
                "reasons": reasons,
                "development_steps": role["development_steps"],
                "score_disclaimer": "Compatibility scores reflect skill/text alignment against role profiles for guidance only — not hiring probability.",
            })

        all_ranked.sort(key=lambda x: x["compatibility_score"], reverse=True)

        # Build side-by-side top-3 comparison across all algorithms
        comparison_summary = {
            "sbert_available": sbert_available,
            "sbert_note": None if sbert_available else "Sentence-BERT model is not currently loaded in RAM; hybrid weights were re-normalized across skill_overlap, TF-IDF, and BM25.",
            "top_3_by_algorithm": {
                "hybrid": [r["title"] for r in sorted(all_ranked, key=lambda x: x["score_breakdown"]["hybrid"], reverse=True)[:3]],
                "skill_overlap": [r["title"] for r in sorted(all_ranked, key=lambda x: x["score_breakdown"]["skill_overlap"], reverse=True)[:3]],
                "tfidf": [r["title"] for r in sorted(all_ranked, key=lambda x: x["score_breakdown"]["tfidf"], reverse=True)[:3]],
                "bm25": [r["title"] for r in sorted(all_ranked, key=lambda x: x["score_breakdown"]["bm25"], reverse=True)[:3]],
                "sbert": (
                    [r["title"] for r in sorted(all_ranked, key=lambda x: x["score_breakdown"]["sbert"] or 0.0, reverse=True)[:3]]
                    if sbert_available else []
                ),
            },
        }

        return {
            "algorithm": selected_method,
            "requested_method_fallback": (selected_method == "sbert" and not sbert_available),
            "total_roles_evaluated": len(all_ranked),
            "recommendations": all_ranked[:max(1, top_k)],
            "comparison_summary": comparison_summary,
        }
