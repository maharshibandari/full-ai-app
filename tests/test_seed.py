from rolefit.engine import build_engine
from rolefit.seed import DEMO_APPLICATIONS, DEMO_PROFILE, seed_demo


def test_seed_creates_three_scored_applications(store):
    count = seed_demo(store, build_engine("lexical"))
    assert count == 3
    applications = store.list_applications()
    assert len(applications) == 3
    assert all(app["score"] is not None for app in applications)
    assert store.get_profile()["name"] == DEMO_PROFILE["name"]


def test_seeded_applications_have_different_statuses(store):
    seed_demo(store, build_engine("lexical"))
    statuses = {app["status"] for app in store.list_applications()}
    assert len(statuses) >= 2


def test_seed_scores_are_ordered_and_explained(store):
    seed_demo(store, build_engine("lexical"))
    applications = store.list_applications()
    best = applications[0]
    assert best["analysis"]["band"] in {"strong", "moderate"}
    assert best["analysis"]["requirements"]
    assert DEMO_APPLICATIONS[0]["company"] in {app["company"] for app in applications}
