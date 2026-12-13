"""The default scoring engine: deterministic, offline, explainable.

The idea is simple and deliberately not magic:

1. Find the skills a job description mentions, using a hand-curated taxonomy.
2. Split the description into requirement lines and weight each one: lines under a
   requirements heading, or carrying words like "must" and "required", weigh 2; lines
   under a "nice to have" heading weigh 1.
3. Check each requirement against the resume, skill by skill, and keep the resume line
   that is the evidence for each match.
4. Score = 78% skill coverage + 12% title alignment + 10% years fit, rounded.

The weights are a judgement call, not a fitted model. They are stated here, in one
place, so a reader can disagree with them and change them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .taxonomy import HIGH_SIGNAL, SKILLS

COVERAGE_WEIGHT = 0.78
TITLE_WEIGHT = 0.12
YEARS_WEIGHT = 0.10

STRONG_BAND = 75
MODERATE_BAND = 50

MUST_WORDS = (
    "must",
    "required",
    "requirement",
    "essential",
    "minimum",
    "at least",
    "proficien",
    "experience with",
    "experience in",
    "knowledge of",
    "familiar",
    "strong",
    "solid",
    "hands-on",
    "deep understanding",
    "ability to",
    "you have",
    "you will need",
)
NICE_WORDS = ("preferred", "nice to have", "bonus", "plus", "desirable", "advantage", "ideally")
HEADER_WORDS = (
    "requirements",
    "qualifications",
    "must have",
    "nice to have",
    "preferred",
    "responsibilities",
    "what you'll do",
    "what you will do",
    "about us",
    "about you",
    "benefits",
    "perks",
    "what we offer",
    "skills",
    "experience",
)
NICE_HEADERS = ("nice to have", "preferred", "bonus", "desirable")

YEARS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:-|to\s+)?\s*(\d+(?:\.\d+)?)?\s*years?", re.I)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")


def _alias_pattern(alias: str) -> re.Pattern:
    # A boundary that also blocks a match inside "html" for "ml" and inside "c++11" for "c++".
    return re.compile(rf"(?<![A-Za-z0-9+#]){re.escape(alias)}(?![A-Za-z0-9+#])", re.I)


_ALIAS_PATTERNS: list[tuple[str, re.Pattern]] = [
    (name, _alias_pattern(alias)) for name, aliases in SKILLS for alias in aliases
]


def skills_in(text: str) -> dict[str, str]:
    """Map canonical skill -> the alias that matched it."""
    found: dict[str, str] = {}
    for name, pattern in _ALIAS_PATTERNS:
        if name in found:
            continue
        match = pattern.search(text)
        if match:
            found[name] = match.group(0)
    return found


def normalise_line(line: str) -> str:
    """Drop bullet characters and numbered-list markers, but keep real numbers.

    "2+ years of Python" must survive; "1. Python" must lose its "1.".
    """
    stripped = re.sub(r"^[\s\-*•·–—]+", "", line)
    return re.sub(r"^\d+[.)\]]\s+", "", stripped).strip()


def _is_header(line: str) -> bool:
    lowered = line.lower().strip(" :")
    if len(line) > 70:
        return False
    return lowered in HEADER_WORDS or (line.endswith(":") and len(line) < 70)


REQUIREMENT_HEADERS = ("requirements", "qualifications", "must have", "skills", "what you need")


def _section_weight(header: str | None) -> int:
    """Only requirement sections weigh 2. Responsibilities are work, not prerequisites.

    Treating a "what you'll do" line as a must-have would double-count duties the resume
    was never going to restate word for word.
    """
    if header is None:
        return 1
    if any(word in header for word in NICE_HEADERS):
        return 1
    if any(word in header for word in REQUIREMENT_HEADERS):
        return 2
    return 1


def split_requirements(description: str) -> list[dict]:
    """Turn a job description into weighted requirement lines.

    Bullet lines are taken as they are; long prose lines are split into sentences so one
    paragraph of responsibilities does not become a single requirement.
    """
    requirements: list[dict] = []
    header: str | None = None
    for raw_line in description.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _is_header(line):
            header = line.lower().strip(" :")
            continue
        pieces = [line] if len(line) < 160 else SENTENCE_SPLIT_RE.split(line)
        for piece in pieces:
            text = normalise_line(piece)
            if len(text) < 8:
                continue
            lowered = text.lower()
            skills = skills_in(text)
            is_nice = any(word in lowered for word in NICE_WORDS) or (
                header is not None and any(word in header for word in NICE_HEADERS)
            )
            is_must = any(word in lowered for word in MUST_WORDS) and not is_nice
            weight = 1 if is_nice else (2 if is_must else _section_weight(header))
            if not skills and not YEARS_RE.search(text) and not is_must:
                continue
            requirements.append(
                {
                    "text": text[:400],
                    "weight": weight,
                    "skills": sorted(skills),
                    "must_have": weight == 2,
                }
            )
    return requirements


def _years_mentioned(text: str) -> float | None:
    best: float | None = None
    for match in YEARS_RE.finditer(text):
        try:
            value = float(match.group(1))
        except ValueError:
            continue
        best = value if best is None else max(best, value)
    return best


def _evidence_line(skill: str, resume: str) -> str:
    patterns = [pattern for name, pattern in _ALIAS_PATTERNS if name == skill]
    for line in resume.splitlines():
        for pattern in patterns:
            if pattern.search(line):
                return normalise_line(line)[:220]
    return ""


def _title_alignment(role: str, target_roles: list[str]) -> tuple[float, str]:
    if not target_roles:
        return 0.5, "no target roles set on the profile"
    role_tokens = {token for token in re.split(r"[^a-z0-9]+", role.lower()) if len(token) > 2}
    best = 0.0
    best_role = target_roles[0]
    for target in target_roles:
        target_tokens = {token for token in re.split(r"[^a-z0-9]+", target.lower()) if len(token) > 2}
        if not target_tokens:
            continue
        overlap = len(role_tokens & target_tokens) / len(target_tokens)
        if overlap > best:
            best, best_role = overlap, target
    return round(best, 3), best_role


@dataclass
class LexicalEngine:
    name: str = "lexical-v1"

    def analyze(self, profile: dict, job: dict) -> dict:
        resume = profile.get("resume_text") or ""
        description = job.get("description") or ""
        role = job.get("role") or ""
        target_roles = [part.strip() for part in (profile.get("target_roles") or "").split(",") if part.strip()]

        resume_skills = skills_in(resume)
        requirements = split_requirements(description)
        notes: list[str] = []

        total_weight = 0.0
        satisfied_weight = 0.0
        missing_skills: dict[str, bool] = {}
        matched_skills: dict[str, str] = {}
        for requirement in requirements:
            skills = requirement["skills"]
            matched = [skill for skill in skills if skill in resume_skills]
            missing = [skill for skill in skills if skill not in resume_skills]
            if skills:
                fraction = len(matched) / len(skills)
            else:
                required_years = _years_mentioned(requirement["text"])
                resume_years = _years_mentioned(resume) or 0.0
                fraction = 1.0 if required_years is None or resume_years >= required_years else 0.0
            requirement["matched"] = matched
            requirement["missing"] = missing
            requirement["satisfied_fraction"] = round(fraction, 3)
            requirement["evidence"] = next(
                (line for line in (_evidence_line(skill, resume) for skill in matched) if line), ""
            )
            total_weight += requirement["weight"]
            satisfied_weight += requirement["weight"] * fraction
            for skill in matched:
                matched_skills.setdefault(skill, requirement["evidence"])
            for skill in missing:
                missing_skills[skill] = missing_skills.get(skill, False) or requirement["must_have"]

        coverage = round(satisfied_weight / total_weight, 3) if total_weight else 0.0
        if not requirements:
            notes.append(
                "No requirements were recognised in this description. That usually means the text "
                "is too short, or it uses vocabulary the skill list does not know."
            )

        title_score, matched_target = _title_alignment(role, target_roles)
        if title_score < 0.5:
            notes.append(f"The job title is a weak match for the profile's target role ({matched_target}).")

        required_years = _years_mentioned(description)
        resume_years = _years_mentioned(resume)
        if required_years is None:
            years_fit = 1.0
        else:
            have = resume_years or 0.0
            years_fit = round(min(1.0, have / required_years), 3)
            if have < required_years:
                notes.append(
                    f"The description asks for {required_years:g}+ years; the resume states "
                    f"{have:g} years."
                )

        score = round(
            100 * (COVERAGE_WEIGHT * coverage + TITLE_WEIGHT * title_score + YEARS_WEIGHT * years_fit)
        )
        score = max(0, min(100, score))

        gaps = [
            {"skill": skill, "must_have": must}
            for skill, must in sorted(missing_skills.items(), key=lambda item: (not item[1], item[0]))
        ]
        if not gaps and requirements:
            notes.append("Every skill the description names also appears in the resume.")

        return {
            "engine": self.name,
            "score": score,
            "band": band_for(score),
            "coverage": coverage,
            "title_alignment": title_score,
            "years_fit": years_fit,
            "required_years": required_years,
            "resume_years": resume_years,
            "matched_skills": sorted(matched_skills),
            "missing_skills": gaps,
            "high_signal_gaps": [gap["skill"] for gap in gaps if gap["skill"] in HIGH_SIGNAL],
            "requirements": requirements,
            "notes": notes,
            "weights": {
                "coverage": COVERAGE_WEIGHT,
                "title_alignment": TITLE_WEIGHT,
                "years_fit": YEARS_WEIGHT,
            },
        }


def band_for(score: int) -> str:
    if score >= STRONG_BAND:
        return "strong"
    if score >= MODERATE_BAND:
        return "moderate"
    return "weak"
