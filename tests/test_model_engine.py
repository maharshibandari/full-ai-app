import pytest

from rolefit.engine.model import EngineError, ModelEngine, parse_analysis


def test_parse_analysis_reads_a_plain_object():
    parsed = parse_analysis('{"score": 71, "matched_skills": ["Python"], "missing_skills": [{"skill": "AWS", "must_have": true}], "notes": ["ok"]}')
    assert parsed["score"] == 71
    assert parsed["matched_skills"] == ["Python"]
    assert parsed["missing_skills"] == [{"skill": "AWS", "must_have": True}]


def test_parse_analysis_handles_a_fenced_reply():
    parsed = parse_analysis('```json\n{"score": 40}\n```')
    assert parsed["score"] == 40


def test_parse_analysis_clamps_and_rounds_the_score():
    assert parse_analysis('{"score": 140}')["score"] == 100
    assert parse_analysis('{"score": -5}')["score"] == 0
    assert parse_analysis('{"score": 63.6}')["score"] == 64


def test_parse_analysis_accepts_plain_string_gaps():
    parsed = parse_analysis('{"score": 50, "missing_skills": ["Kubernetes"]}')
    assert parsed["missing_skills"] == [{"skill": "Kubernetes", "must_have": False}]


@pytest.mark.parametrize(
    "reply, message",
    [
        ("no json here", "did not return a JSON object"),
        ('{"matched_skills": []}', "no numeric score"),
        ('{"score": "high"}', "no numeric score"),
        ('[1, 2, 3]', "did not return a JSON object"),
    ],
)
def test_parse_analysis_rejects_unusable_replies(reply, message):
    with pytest.raises(EngineError, match=message):
        parse_analysis(reply)


def test_model_engine_returns_the_same_shape_as_the_lexical_engine():
    def fake_post(url, payload, headers):
        assert url.endswith("/chat/completions")
        assert payload["temperature"] == 0
        return {"choices": [{"message": {"content": '{"score": 80, "matched_skills": ["Python"], "missing_skills": [], "notes": ["good fit"]}'}}]}

    engine = ModelEngine(post=fake_post)
    analysis = engine.analyze({"resume_text": "python"}, {"role": "AI Engineer", "description": "jd"})
    assert analysis["score"] == 80
    assert analysis["band"] == "strong"
    assert analysis["engine"].startswith("model:")
    assert analysis["requirements"] == []


def test_model_engine_reports_an_unreachable_server():
    def broken_post(url, payload, headers):
        raise OSError("connection refused")

    with pytest.raises(EngineError, match="could not reach the model server"):
        ModelEngine(post=broken_post).analyze({"resume_text": ""}, {"role": "", "description": ""})


def test_model_engine_rejects_a_strange_response_shape():
    with pytest.raises(EngineError, match="unexpected response shape"):
        ModelEngine(post=lambda *a: {"unexpected": True}).analyze({"resume_text": ""}, {"role": "", "description": ""})
