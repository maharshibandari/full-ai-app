"""The labelled set is a regression check: it must stay honest and must not get worse."""

from rolefit.engine import build_engine
from rolefit.eval_cases import CASES, evaluate


def test_the_eval_set_has_ten_labelled_cases():
    assert len(CASES) == 10
    assert {case["expected"] for case in CASES} == {"strong", "moderate", "weak"}


def test_band_agreement_stays_at_or_above_nine_of_ten():
    report = evaluate(build_engine("lexical"))
    assert report["total"] == 10
    assert report["correct"] >= 9, [row for row in report["cases"] if not row["ok"]]


def test_evaluation_is_deterministic():
    first = evaluate(build_engine("lexical"))
    second = evaluate(build_engine("lexical"))
    assert [row["score"] for row in first["cases"]] == [row["score"] for row in second["cases"]]


def test_scoring_a_case_is_fast():
    report = evaluate(build_engine("lexical"))
    assert report["median_ms"] < 50
