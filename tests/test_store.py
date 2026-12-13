import pytest

from rolefit.store import STATUSES, Store


def test_profile_round_trip(store):
    store.save_profile("A", "headline", "AI Engineer", "resume text")
    profile = store.get_profile()
    assert profile["name"] == "A"
    assert profile["resume_text"] == "resume text"
    assert profile["updated_at"]


def test_profile_upsert_keeps_one_row(store):
    store.save_profile("A", "", "", "first")
    store.save_profile("B", "", "", "second")
    assert store.get_profile()["name"] == "B"
    assert store.get_profile()["resume_text"] == "second"


def test_an_empty_store_returns_an_empty_profile(store):
    assert store.get_profile()["resume_text"] == ""


def test_create_and_fetch_an_application(store):
    analysis = {"score": 71, "band": "moderate"}
    application_id = store.create_application("Acme", "AI Engineer", "jd text", analysis, "lexical-v1")
    record = store.get_application(application_id)
    assert record["company"] == "Acme"
    assert record["status"] == "saved"
    assert record["score"] == 71
    assert record["analysis"] == analysis


def test_an_application_can_be_saved_without_an_analysis(store):
    application_id = store.create_application("Acme", "Role", "jd", None, "")
    assert store.get_application(application_id)["score"] is None


def test_listing_is_ordered_by_score_then_date(store):
    store.create_application("Low", "Role", "jd", {"score": 10}, "lexical-v1")
    store.create_application("High", "Role", "jd", {"score": 90}, "lexical-v1")
    store.create_application("Unscored", "Role", "jd", None, "")
    assert [row["company"] for row in store.list_applications()] == ["High", "Low", "Unscored"]


def test_listing_can_filter_by_status(store):
    first = store.create_application("A", "Role", "jd", None, "")
    store.create_application("B", "Role", "jd", None, "")
    store.set_status(first, "applied")
    assert [row["company"] for row in store.list_applications(status="applied")] == ["A"]


@pytest.mark.parametrize("status", STATUSES)
def test_every_status_is_accepted(store, status):
    application_id = store.create_application("A", "Role", "jd", None, "")
    assert store.set_status(application_id, status) is True
    assert store.get_application(application_id)["status"] == status


def test_unknown_status_is_rejected(store):
    application_id = store.create_application("A", "Role", "jd", None, "")
    with pytest.raises(ValueError):
        store.set_status(application_id, "ghosted")


def test_status_update_on_a_missing_row_reports_false(store):
    assert store.set_status(999, "applied") is False


def test_notes_and_delete(store):
    application_id = store.create_application("A", "Role", "jd", None, "")
    assert store.set_notes(application_id, "call back Friday") is True
    assert store.get_application(application_id)["notes"] == "call back Friday"
    assert store.delete_application(application_id) is True
    assert store.get_application(application_id) is None
    assert store.delete_application(application_id) is False


def test_reanalysis_replaces_the_score(store):
    application_id = store.create_application("A", "Role", "jd", {"score": 10}, "lexical-v1")
    store.update_analysis(application_id, {"score": 88, "band": "strong"}, "lexical-v1")
    assert store.get_application(application_id)["score"] == 88


def test_counts_by_status_includes_empty_statuses(store):
    store.create_application("A", "Role", "jd", None, "")
    counts = store.counts_by_status()
    assert set(counts) == set(STATUSES)
    assert counts["saved"] == 1
    assert counts["offer"] == 0


def test_store_creates_its_parent_directory(tmp_path):
    nested = tmp_path / "data" / "nested" / "rolefit.db"
    Store(nested)
    assert nested.exists()
