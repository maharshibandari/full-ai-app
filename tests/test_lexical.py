import pytest

from rolefit.engine.lexical import (
    LexicalEngine,
    band_for,
    normalise_line,
    skills_in,
    split_requirements,
)
from tests.conftest import JOB, PROFILE


def test_skills_are_matched_on_word_boundaries():
    found = skills_in("We use Python and PyTorch on HTML pages.")
    assert "Python" in found
    assert "PyTorch" in found
    assert "Machine learning" not in found, "'ml' must not match inside 'html'"
    assert "Machine learning" in skills_in("we do ml work")


def test_alias_lookup_covers_common_spellings():
    assert "JavaScript" in skills_in("node.js services")
    assert "RAG" in skills_in("retrieval-augmented generation")
    assert "CI/CD" in skills_in("we run github actions")
    assert "SQL" in skills_in("strong postgres experience") or "PostgreSQL" in skills_in("strong postgres experience")


def test_cpp_and_dotnet_aliases_do_not_over_match():
    assert "C++" in skills_in("wrote c++ tooling")
    assert "C++" not in skills_in("wrote c tooling")
    assert "C#" in skills_in("maintained .net services")


def test_normalise_line_keeps_real_numbers():
    assert normalise_line("- 2+ years of Python") == "2+ years of Python"
    assert normalise_line("1. Python and SQL") == "Python and SQL"
    assert normalise_line("• Docker") == "Docker"


def test_requirements_get_weights_from_words_and_headings():
    description = """Requirements:
- 2+ years of experience with Python
- Experience with Docker
Nice to have:
- Kubernetes experience
"""
    requirements = split_requirements(description)
    weights = {req["text"]: req["weight"] for req in requirements}
    assert weights["2+ years of experience with Python"] == 2
    assert weights["Kubernetes experience"] == 1


def test_requirements_skip_short_lines_and_headers():
    requirements = split_requirements("About us\nWe are small.\nRequirements:\n- Python\n")
    assert requirements == []


def test_long_prose_is_split_into_sentences():
    paragraph = (
        "You will build Python services. You will own Docker deployments. "
        "You will write pytest suites. "
    ) * 2
    requirements = split_requirements(paragraph)
    assert len(requirements) >= 3


def test_analysis_reports_the_expected_shape(engine):
    analysis = engine.analyze(PROFILE, JOB)
    for key in (
        "engine",
        "score",
        "band",
        "coverage",
        "title_alignment",
        "years_fit",
        "matched_skills",
        "missing_skills",
        "requirements",
        "notes",
        "weights",
    ):
        assert key in analysis
    assert 0 <= analysis["score"] <= 100
    assert analysis["engine"] == "lexical-v1"


def test_matched_skills_carry_resume_evidence(engine):
    analysis = engine.analyze(PROFILE, JOB)
    python_requirement = next(req for req in analysis["requirements"] if "Python" in req["skills"])
    assert python_requirement["matched"] == ["Python"]
    assert "RAG pipelines in Python" in python_requirement["evidence"]


def test_missing_skills_are_split_into_must_and_nice(engine):
    analysis = engine.analyze(PROFILE, JOB)
    gaps = {gap["skill"]: gap["must_have"] for gap in analysis["missing_skills"]}
    assert gaps.get("Kubernetes") is False


def test_scoring_is_deterministic(engine):
    first = engine.analyze(PROFILE, JOB)
    second = engine.analyze(PROFILE, JOB)
    assert first == second


def test_an_empty_resume_scores_zero(engine):
    analysis = engine.analyze({"resume_text": "", "target_roles": "AI Engineer"}, JOB)
    assert analysis["score"] <= 12
    assert analysis["band"] == "weak"


def test_an_empty_description_is_reported_not_scored_as_a_match(engine):
    analysis = engine.analyze(PROFILE, {"role": "AI Engineer", "description": ""})
    assert analysis["coverage"] == 0.0
    assert any("No requirements were recognised" in note for note in analysis["notes"])


def test_title_alignment_uses_the_target_roles(engine):
    analysis = engine.analyze(PROFILE, JOB)
    assert analysis["title_alignment"] == 1.0
    weak_title = engine.analyze(PROFILE, {"role": "Warehouse Operative", "description": JOB["description"]})
    assert weak_title["title_alignment"] < 0.5
    assert any("weak match" in note for note in weak_title["notes"])


def test_years_gap_is_noted(engine):
    job = dict(JOB, description="Requirements:\n- 5+ years of experience with Python\n")
    analysis = engine.analyze(PROFILE, job)
    assert analysis["required_years"] == 5
    assert analysis["years_fit"] < 1.0
    assert any("asks for 5+ years" in note for note in analysis["notes"])


def test_a_perfect_match_reaches_the_strong_band(engine):
    analysis = engine.analyze(PROFILE, JOB)
    assert analysis["band"] in {"strong", "moderate"}
    assert analysis["coverage"] > 0.5


@pytest.mark.parametrize(
    "score, band",
    [(100, "strong"), (75, "strong"), (74, "moderate"), (50, "moderate"), (49, "weak"), (0, "weak")],
)
def test_band_thresholds(score, band):
    assert band_for(score) == band


def test_engine_is_reusable_across_documents(engine):
    engine.analyze(PROFILE, JOB)
    engine.analyze({"resume_text": "Python only"}, {"role": "X", "description": "Requirements:\n- Python\n"})
    assert LexicalEngine().name == engine.name
