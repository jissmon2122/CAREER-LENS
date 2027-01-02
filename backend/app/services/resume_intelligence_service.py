"""
Advanced AI Resume Intelligence Service for CareerLens 2.0 (Module 1).

Design principles:
- Keeps ExtractionService.extract_skills() untouched as the regex baseline.
- Adds contextual extraction with a normalised skill taxonomy and alias mapping.
- Every extracted skill stores the exact supporting resume sentence & section (never fabricated).
- Filters negated mentions (e.g. "no experience with Java", "familiar with but have not used AWS").
- Detects missing resume sections, weak bullet descriptions, and actionable improvements.
- Never logs raw resume text or personal details.
"""

import re
import time
import logging
from typing import Dict, List, Any
from app.services.extraction_service import ExtractionService

logger = logging.getLogger(__name__)

# Section heading detectors used to tag each extracted sentence with its owning section
_SECTION_HEADER_PATTERNS = [
    ("contact", re.compile(r"^\s*(contact|personal details|contact information)\s*:?\s*$", re.IGNORECASE)),
    ("summary", re.compile(r"^\s*(summary|objective|career objective|profile summary|about me)\s*:?\s*$", re.IGNORECASE)),
    ("education", re.compile(r"^\s*(education|academic background|qualifications?|academic credentials)\s*:?\s*$", re.IGNORECASE)),
    ("skills", re.compile(r"^\s*(skills|technical skills|core competencies|key competencies|technologies|tech stack)\s*:?\s*$", re.IGNORECASE)),
    ("projects", re.compile(r"^\s*(projects|academic projects|key projects|personal projects)\s*:?\s*$", re.IGNORECASE)),
    ("experience", re.compile(r"^\s*(experience|work experience|professional experience|employment history)\s*:?\s*$", re.IGNORECASE)),
    ("internships", re.compile(r"^\s*(internships?|industrial training)\s*:?\s*$", re.IGNORECASE)),
    ("certifications", re.compile(r"^\s*(certifications?|certificates?|professional certifications?|licenses?)\s*:?\s*$", re.IGNORECASE)),
    ("achievements", re.compile(r"^\s*(achievements?|awards?|accomplishments?|honors?)\s*:?\s*$", re.IGNORECASE)),
    ("languages", re.compile(r"^\s*(languages?|languages known)\s*:?\s*$", re.IGNORECASE)),
]

# Contextual negation phrases indicating the candidate explicitly lacks a skill
_NEGATION_RE = re.compile(
    r"\b(?:no|zero|without|never|not|lack(?:ing)?|haven['’]?t|have\s+not|did\s+not|didn['’]?t)\b"
    r"(?:\s+\w+){0,4}\s+(?:experience|knowledge|skills?|proficiency|exposure|used?|worked|familiarity)?\s*"
    r"(?:in|with|on|of)?\s*$",
    re.IGNORECASE,
)

# Aspirational / future-intent phrases (e.g. "I want to learn Python", "planning to study AWS")
# These must NOT be extracted as possessed skills.
_ASPIRATIONAL_RE = re.compile(
    r"\b(?:want(?:s|ed)?\s+to\s+learn|hop(?:e|es|ing)\s+to\s+learn|plan(?:s|ning)?\s+to\s+(?:learn|study|explore)|"
    r"eager\s+to\s+learn|looking\s+to\s+learn|interested\s+in\s+learning|aim(?:s|ing)?\s+to\s+learn|"
    r"intending\s+to\s+learn|would\s+like\s+to\s+learn|goal\s+is\s+to\s+learn|will\s+learn|keen\s+to\s+learn|"
    r"wish(?:es)?\s+to\s+learn|yet\s+to\s+learn)\b",
    re.IGNORECASE,
)

# Action verbs for bullet strength analysis
_STRONG_ACTION_VERBS = {
    "built", "designed", "developed", "engineered", "implemented", "created", "automated",
    "optimized", "reduced", "increased", "improved", "deployed", "launched", "architected",
    "analyzed", "analysed", "led", "managed", "streamlined", "migrated", "integrated",
    "trained", "evaluated", "delivered", "achieved", "resolved", "refactored", "tested",
}

_WEAK_OPENERS_RE = re.compile(
    r"^\s*(?:worked on|helped with|responsible for|did|made|assisted in|involved in|participated in|tasked with)\b",
    re.IGNORECASE,
)

_METRIC_RE = re.compile(r"(?:\b\d+(?:\.\d+)?%|\b\d+x\b|\b\d+\s*\+|\$\d+|₹\d+|\b\d+\s*(?:ms|s|sec|users|records|rows|pages|apis|models|projects|hours|days|weeks)\b)", re.IGNORECASE)

_ESSENTIAL_SECTIONS = ["contact", "education", "skills", "projects", "experience", "certifications", "achievements"]


class ResumeIntelligenceService:
    _taxonomy_cache = None
    _compiled_terms = None

    @classmethod
    def get_taxonomy(cls) -> Dict[str, Any]:
        """Build normalised skill taxonomy mapping canonical names, aliases, and categories."""
        if cls._taxonomy_cache is not None:
            return cls._taxonomy_cache

        raw_dict = ExtractionService.get_skills_dictionary()
        aliases = {k.lower().strip(): v for k, v in (raw_dict.get("aliases") or {}).items()}
        tech_cats = raw_dict.get("technical_skills") or {}
        soft_list = raw_dict.get("soft_skills") or []

        # Canonical term -> list of categories
        term_categories: Dict[str, List[str]] = {}
        match_surface_forms: List[Dict[str, str]] = []
        seen_surface = set()

        for category, skills in tech_cats.items():
            for sk in skills:
                raw_clean = sk.strip()
                canonical = aliases.get(raw_clean.lower(), raw_clean)
                term_categories.setdefault(canonical, [])
                if category not in term_categories[canonical]:
                    term_categories[canonical].append(category)

                surface_key = raw_clean.lower()
                if surface_key not in seen_surface:
                    seen_surface.add(surface_key)
                    match_surface_forms.append({
                        "surface": raw_clean,
                        "canonical": canonical,
                        "category": category,
                        "kind": "technical",
                    })

        # Also include alias keys directly so e.g. "reactjs", "k8s", "golang" match with evidence
        for alias_key, target_canonical in aliases.items():
            if alias_key not in seen_surface and len(alias_key) >= 2:
                cats = term_categories.get(target_canonical, ["general_technical"])
                seen_surface.add(alias_key)
                match_surface_forms.append({
                    "surface": alias_key,
                    "canonical": target_canonical,
                    "category": cats[0],
                    "kind": "technical",
                })

        for soft in soft_list:
            raw_clean = soft.strip()
            surface_key = raw_clean.lower()
            if surface_key not in seen_surface:
                seen_surface.add(surface_key)
                match_surface_forms.append({
                    "surface": raw_clean,
                    "canonical": raw_clean,
                    "category": "soft_skills",
                    "kind": "soft",
                })

        # Match longer surface forms first to prefer e.g. "Machine Learning" over "C"
        match_surface_forms.sort(key=lambda item: len(item["surface"]), reverse=True)

        cls._compiled_terms = [
            (
                item["canonical"],
                item["category"],
                item["kind"],
                re.compile(r"(?<![a-zA-Z0-9])" + re.escape(item["surface"]) + r"(?![a-zA-Z0-9])", re.IGNORECASE),
            )
            for item in match_surface_forms
        ]
        cls._taxonomy_cache = {
            "term_categories": term_categories,
            "aliases": aliases,
            "total_surface_forms": len(match_surface_forms),
            "total_canonical_technical": len(term_categories),
        }
        return cls._taxonomy_cache

    @staticmethod
    def split_into_sectioned_sentences(text: str) -> List[Dict[str, str]]:
        """Split resume text into clean sentences/lines tagged with their owning section."""
        if not text:
            return []

        results: List[Dict[str, str]] = []
        current_section = "header"

        for raw_line in text.splitlines():
            clean_line = raw_line.strip().lstrip("-•*▪●▸‣ ").strip()
            if not clean_line:
                continue

            # Detect standalone section heading
            matched_header = None
            if len(clean_line) <= 45:
                for sec_name, pat in _SECTION_HEADER_PATTERNS:
                    if pat.match(clean_line):
                        matched_header = sec_name
                        break
            if matched_header:
                current_section = matched_header
                continue

            # Keep sentence chunks manageable while preserving exact original substring
            parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", clean_line)
            for part in parts:
                s = part.strip()
                if len(s) >= 2:
                    results.append({"section": current_section, "text": s[:400]})

        return results

    @classmethod
    def _is_negated_match(cls, sentence: str, match_start: int) -> bool:
        """Return True if the phrase immediately before match_start negates possession of the skill."""
        prefix = sentence[max(0, match_start - 55):match_start]
        if _NEGATION_RE.search(prefix):
            return True
        # Simple explicit check for "not familiar with X" / "no X"
        low = prefix.lower().rstrip()
        if low.endswith(("no", "not", "without", "never")):
            return True
        return False

    @classmethod
    def _is_aspirational_match(cls, sentence: str, match_start: int) -> bool:
        """Return True if the phrase before match_start expresses future intent to learn, not current skill."""
        prefix = sentence[max(0, match_start - 70):match_start]
        if _ASPIRATIONAL_RE.search(prefix):
            return True
        return False

    @classmethod
    def extract_skills_contextual(cls, text: str) -> Dict[str, Any]:
        """
        Contextual skill extraction with normalised taxonomy & sentence-level evidence.
        Every returned skill includes the exact supporting resume sentence(s) and section(s).
        """
        t0 = time.perf_counter()
        cls.get_taxonomy()

        sentences = cls.split_into_sectioned_sentences(text)
        tech_evidence: Dict[str, List[Dict[str, Any]]] = {}
        tech_by_category: Dict[str, set] = {}
        soft_evidence: Dict[str, List[Dict[str, Any]]] = {}
        negated_mentions: List[Dict[str, str]] = []
        aspirational_mentions: List[Dict[str, str]] = []

        for entry in sentences:
            sent_text = entry["text"]
            section = entry["section"]

            for canonical, category, kind, regex in cls._compiled_terms:
                match = regex.search(sent_text)
                if not match:
                    continue

                if cls._is_negated_match(sent_text, match.start()):
                    negated_mentions.append({
                        "skill": canonical,
                        "section": section,
                        "evidence": sent_text,
                    })
                    continue

                if cls._is_aspirational_match(sent_text, match.start()):
                    aspirational_mentions.append({
                        "skill": canonical,
                        "section": section,
                        "evidence": sent_text,
                    })
                    continue

                if section in ("experience", "projects", "internships"):
                    conf_source = "project_or_experience"
                elif section == "certifications":
                    conf_source = "certification"
                else:
                    conf_source = "resume_claimed"

                evidence_item = {
                    "skill": canonical,
                    "category": category,
                    "kind": kind,
                    "section": section,
                    "evidence_sentence": sent_text,
                    "matched_term": match.group(0),
                    "confidence_source": conf_source,
                }

                if kind == "technical":
                    existing = tech_evidence.setdefault(canonical, [])
                    # Keep up to 3 distinct supporting sentences per skill
                    if len(existing) < 3 and all(e["evidence_sentence"] != sent_text for e in existing):
                        existing.append(evidence_item)
                    tech_by_category.setdefault(category, set()).add(canonical)
                else:
                    existing = soft_evidence.setdefault(canonical, [])
                    if len(existing) < 2 and all(e["evidence_sentence"] != sent_text for e in existing):
                        existing.append(evidence_item)

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        categorized_sorted = {cat: sorted(list(vals)) for cat, vals in sorted(tech_by_category.items())}

        all_evidence = []
        for skill in sorted(tech_evidence.keys()):
            sources = {e["confidence_source"] for e in tech_evidence[skill]}
            if "project_or_experience" in sources:
                strength = "project_or_experience"
            elif "certification" in sources:
                strength = "certification"
            else:
                strength = "resume_claimed"
            all_evidence.append({
                "skill": skill,
                "kind": "technical",
                "categories": sorted(list({e["category"] for e in tech_evidence[skill]})),
                "evidence_count": len(tech_evidence[skill]),
                "evidence_strength": strength,
                "sections": sorted(list({e["section"] for e in tech_evidence[skill]})),
                "evidence": tech_evidence[skill],
            })
        for skill in sorted(soft_evidence.keys()):
            all_evidence.append({
                "skill": skill,
                "kind": "soft",
                "categories": ["soft_skills"],
                "evidence_count": len(soft_evidence[skill]),
                "evidence_strength": "resume_claimed",
                "sections": sorted(list({e["section"] for e in soft_evidence[skill]})),
                "evidence": soft_evidence[skill],
            })

        return {
            "technical_skills": sorted(list(tech_evidence.keys())),
            "categorized_technical_skills": categorized_sorted,
            "soft_skills": sorted(list(soft_evidence.keys())),
            "skill_evidence": all_evidence,
            "negated_mentions_excluded": negated_mentions,
            "aspirational_mentions_excluded": aspirational_mentions,
            "extraction_time_ms": elapsed_ms,
        }

    @staticmethod
    def extract_achievements(text: str) -> List[str]:
        """Extract explicit achievement/award bullets when an Achievements section exists."""
        if not text:
            return []
        m = re.search(
            r"(?:achievements?|awards?|accomplishments?|honors?)\b(.*?)"
            r"(?=\n\s*(?:projects|experience|education|skills|certifications|languages|references)\b|$)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        if not m:
            return []
        lines = [line.strip().lstrip("-•*▪● ").strip() for line in m.group(1).splitlines()]
        return [ln for ln in lines if len(ln) >= 8][:5]

    @staticmethod
    def detect_missing_sections(sections_detected: List[str], contact_info: Dict[str, Any]) -> List[Dict[str, str]]:
        """Identify essential resume sections missing from the uploaded document."""
        secs = {s.lower() for s in (sections_detected or [])}
        missing = []

        if "contact" not in secs and not (contact_info.get("email_present") and contact_info.get("phone_present")):
            missing.append({
                "section": "contact",
                "severity": "HIGH",
                "reason": "Complete contact details (email and phone) were not detected.",
            })
        if "education" not in secs:
            missing.append({
                "section": "education",
                "severity": "HIGH",
                "reason": "No dedicated Education section detected.",
            })
        if "skills" not in secs:
            missing.append({
                "section": "skills",
                "severity": "HIGH",
                "reason": "No Skills section heading detected — ATS parsers rely on explicit skill sections.",
            })
        if "projects" not in secs:
            missing.append({
                "section": "projects",
                "severity": "MEDIUM",
                "reason": "No Projects section detected. Students and freshers benefit strongly from 2–3 concrete projects.",
            })
        if "experience" not in secs and "internships" not in secs:
            missing.append({
                "section": "experience",
                "severity": "MEDIUM",
                "reason": "No Work Experience or Internship section detected.",
            })
        if "certifications" not in secs:
            missing.append({
                "section": "certifications",
                "severity": "LOW",
                "reason": "No Certifications section detected (optional, helpful for role readiness).",
            })
        if "achievements" not in secs:
            missing.append({
                "section": "achievements",
                "severity": "LOW",
                "reason": "No Achievements or Awards section detected (optional).",
            })

        return missing

    @classmethod
    def detect_weak_descriptions(cls, text: str) -> List[Dict[str, str]]:
        """Flag overly short, vague, or metric-less bullet points in projects/experience."""
        sentences = cls.split_into_sectioned_sentences(text)
        weak = []

        for entry in sentences:
            if entry["section"] not in ("projects", "experience", "internships"):
                continue
            line = entry["text"]
            words = line.split()
            # Skip short title-like headers with no verb
            if len(words) < 3:
                continue

            reasons = []
            if len(words) < 8:
                reasons.append("Too brief — describe what you built, which tools you used, and the outcome.")
            if _WEAK_OPENERS_RE.search(line):
                reasons.append("Starts with passive phrasing (e.g. 'worked on' / 'helped with'); use a strong action verb.")
            if len(words) >= 8 and not _METRIC_RE.search(line):
                reasons.append("No measurable outcome or scope detected (e.g. count, %, latency, users).")

            if reasons:
                weak.append({
                    "section": entry["section"],
                    "text": line[:200],
                    "issues": reasons,
                })
            if len(weak) >= 6:
                break

        return weak

    @classmethod
    def enrich_analysis(cls, raw_text: str, sections_detected: List[str], contact_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run BOTH baseline regex extraction and contextual taxonomy extraction,
        returning comparison metadata plus evidence, missing sections, weak descriptions,
        and achievements — all strictly traceable to the uploaded resume text.
        """
        t0_base = time.perf_counter()
        baseline_skills = ExtractionService.extract_skills(raw_text)
        base_ms = round((time.perf_counter() - t0_base) * 1000.0, 2)

        contextual = cls.extract_skills_contextual(raw_text)
        missing_sections = cls.detect_missing_sections(sections_detected, contact_info)
        weak_descriptions = cls.detect_weak_descriptions(raw_text)
        achievements = cls.extract_achievements(raw_text)

        return {
            "technical_skills": contextual["technical_skills"],
            "categorized_technical_skills": contextual["categorized_technical_skills"],
            "soft_skills": contextual["soft_skills"],
            "skill_evidence": contextual["skill_evidence"],
            "negated_mentions_excluded": contextual["negated_mentions_excluded"],
            "aspirational_mentions_excluded": contextual["aspirational_mentions_excluded"],
            "achievements": achievements,
            "missing_sections": missing_sections,
            "weak_descriptions": weak_descriptions,
            "extraction_metadata": {
                "method": "hybrid_contextual_taxonomy",
                "baseline_method": "regex_dictionary_baseline",
                "baseline_technical_count": len(baseline_skills.get("technical_skills", [])),
                "contextual_technical_count": len(contextual["technical_skills"]),
                "baseline_soft_count": len(baseline_skills.get("soft_skills", [])),
                "contextual_soft_count": len(contextual["soft_skills"]),
                "baseline_time_ms": base_ms,
                "contextual_time_ms": contextual["extraction_time_ms"],
                "taxonomy_canonical_skills": cls.get_taxonomy()["total_canonical_technical"],
                "taxonomy_surface_forms": cls.get_taxonomy()["total_surface_forms"],
                "note": "Every extracted skill stores the exact supporting sentence from the uploaded document. Negated and aspirational ('want to learn') mentions are excluded.",
            },
        }

    @classmethod
    def analyze_resume_vs_jd(cls, resume_analysis: Dict[str, Any], job_description: str) -> Dict[str, Any]:
        """
        Feature 4: Advanced ATS Resume vs. Job Description Keyword & Section Analysis.
        Compares candidate resume text and skills strictly against the pasted job description.
        """
        jd_text = (job_description or "").strip()
        if not jd_text:
            return {"error": "Job description text is required."}

        jd_extracted = cls.extract_skills_contextual(jd_text)
        jd_tech = set(jd_extracted["technical_skills"])
        jd_soft = set(jd_extracted["soft_skills"])

        res_tech = set((resume_analysis or {}).get("technical_skills") or [])
        res_soft = set((resume_analysis or {}).get("soft_skills") or [])

        res_tech_lower = {s.lower(): s for s in res_tech}
        matched_tech = sorted([s for s in jd_tech if s.lower() in res_tech_lower])
        missing_tech = sorted([s for s in jd_tech if s.lower() not in res_tech_lower])

        res_soft_lower = {s.lower(): s for s in res_soft}
        matched_soft = sorted([s for s in jd_soft if s.lower() in res_soft_lower])
        missing_soft = sorted([s for s in jd_soft if s.lower() not in res_soft_lower])

        # General important JD word overlap (non-stopword tokens len >= 4)
        stop = {
            "with", "that", "this", "from", "have", "will", "your", "team", "work", "role",
            "skills", "experience", "required", "preferred", "using", "strong", "ability",
            "years", "good", "knowledge", "must", "plus", "about", "candidate", "looking",
            "join", "company", "build", "develop", "working", "across", "into", "more", "than",
        }
        jd_tokens = {w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", jd_text) if w.lower() not in stop}
        resume_raw = ((resume_analysis or {}).get("raw_text") or "").lower()
        res_tokens = {w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", resume_raw)}
        token_overlap_pct = (len(jd_tokens & res_tokens) / max(1, len(jd_tokens))) * 100.0 if jd_tokens else 0.0

        tech_pct = (len(matched_tech) / len(jd_tech)) * 100.0 if jd_tech else 100.0
        soft_pct = (len(matched_soft) / len(jd_soft)) * 100.0 if jd_soft else 100.0
        ats_base = float((resume_analysis or {}).get("ats_score") or 60.0)

        # Transparent weighted score: 55% tech keywords, 15% soft, 15% general terminology, 15% baseline ATS formatting
        jd_ats_score = round(min(100.0, tech_pct * 0.55 + soft_pct * 0.15 + token_overlap_pct * 0.15 + ats_base * 0.15), 1)

        missing_sections = (resume_analysis or {}).get("missing_sections") or []
        recommendations = []
        if missing_tech:
            recommendations.append(f"Add verifiable project or work-experience bullets demonstrating: {', '.join(missing_tech[:6])} (only if you genuinely possess them).")
        if missing_soft:
            recommendations.append(f"Where truthful, highlight soft skills mentioned in the JD: {', '.join(missing_soft[:4])}.")
        if missing_sections:
            recommendations.append(f"Address missing resume sections: {', '.join(m['section'] for m in missing_sections[:4])}.")
        weak = (resume_analysis or {}).get("weak_descriptions") or []
        if weak:
            recommendations.append(f"Strengthen {len(weak)} brief or metric-less bullet(s) using action verbs and measurable outcomes.")
        if not recommendations:
            recommendations.append("Strong keyword alignment with the pasted JD. Verify every claim with SkillProof assessments or project links.")

        return {
            "jd_ats_match_score": jd_ats_score,
            "score_breakdown": {
                "technical_keyword_match_pct": round(tech_pct, 1),
                "soft_skill_match_pct": round(soft_pct, 1),
                "jd_terminology_overlap_pct": round(token_overlap_pct, 1),
                "baseline_resume_ats_score": round(ats_base, 1),
                "weights": "55% technical + 15% soft + 15% JD terminology + 15% base ATS formatting",
            },
            "matched_technical_keywords": matched_tech,
            "missing_technical_keywords": missing_tech,
            "matched_soft_keywords": matched_soft,
            "missing_soft_keywords": missing_soft,
            "section_feedback": missing_sections,
            "formatting_recommendations": [
                "Use standard section headings (Education, Skills, Projects, Experience, Certifications).",
                "Avoid multi-column tables, images, or text embedded inside graphics that ATS parsers skip.",
                "Never stuff keywords you cannot defend in an interview or assessment.",
            ],
            "actionable_recommendations": recommendations,
            "disclaimer": "Heuristic ATS keyword & structure analysis — does not guarantee shortlisting by any employer's ATS.",
        }
