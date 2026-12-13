import json

from rolefit.app import RoleFitApp
from rolefit.engine.model import EngineError
from rolefit.store import Store


def body(response) -> str:
    return response[2].decode()


def test_dashboard_renders_empty_state(app):
    status, content_type, payload = app.dispatch("GET", "/")
    assert status == 200
    assert content_type.startswith("text/html")
    assert "No applications yet" in payload.decode()
    assert "Add your" in payload.decode() or "no resume text yet" in payload.decode()


def test_profile_page_and_save(app, store):
    status, _ctype, payload = app.dispatch("POST", "/profile", {
        "name": "Test", "headline": "AI engineer", "target_roles": "AI Engineer", "resume_text": "Python, PyTorch",
    })
    assert status == 200
    assert "Saved." in payload.decode()
    assert store.get_profile()["resume_text"] == "Python, PyTorch"
    assert "Python, PyTorch" in body(app.dispatch("GET", "/profile"))


def test_creating_an_application_scores_it_and_redirects(app, seeded_store):
    status, _ctype, payload = app.dispatch("POST", "/applications", {
        "company": "Acme", "role": "AI Engineer",
        "description": "Requirements:\n- Experience with Python and PyTorch\n- Docker\n",
    })
    assert status == 303
    assert payload.decode() == "/applications/1"
    record = seeded_store.get_application(1)
    assert record["score"] > 0
    assert record["analysis"]["engine"] == "lexical-v1"


def test_a_missing_field_is_a_400_with_a_message(app, seeded_store):
    status, _ctype, payload = app.dispatch("POST", "/applications", {"company": "Acme", "role": "", "description": "jd"})
    assert status == 400
    assert "all required" in payload.decode()


def test_detail_page_shows_score_gaps_and_requirements(app, seeded_store):
    app.dispatch("POST", "/applications", {
        "company": "Acme", "role": "AI Engineer",
        "description": "Requirements:\n- Experience with Python and Kubernetes\n",
    })
    status, _ctype, payload = app.dispatch("GET", "/applications/1")
    page = payload.decode()
    assert status == 200
    assert "Acme" in page
    assert "Requirement by requirement" in page
    assert "Kubernetes" in page


def test_status_and_notes_updates_redirect(app, seeded_store):
    seeded_store.create_application("Acme", "Role", "jd", None, "")
    status, _ctype, payload = app.dispatch("POST", "/applications/1/status", {"status": "interviewing"})
    assert status == 303
    assert seeded_store.get_application(1)["status"] == "interviewing"
    assert app.dispatch("POST", "/applications/1/notes", {"notes": "call Friday"})[0] == 303
    assert seeded_store.get_application(1)["notes"] == "call Friday"


def test_an_unknown_status_is_refused(app, seeded_store):
    seeded_store.create_application("Acme", "Role", "jd", None, "")
    status, _ctype, payload = app.dispatch("POST", "/applications/1/status", {"status": "ghosted"})
    assert status == 400
    assert "Unknown status" in payload.decode()


def test_delete_removes_the_row_and_redirects_home(app, seeded_store):
    seeded_store.create_application("Acme", "Role", "jd", None, "")
    assert app.dispatch("POST", "/applications/1/delete")[0] == 303
    assert seeded_store.get_application(1) is None


def test_reanalyze_keeps_the_row_and_updates_the_score(app, seeded_store):
    seeded_store.create_application("Acme", "AI Engineer", "Requirements:\n- Experience with Python\n", None, "")
    status, _ctype, payload = app.dispatch("POST", "/applications/1/reanalyze")
    assert status == 200
    assert seeded_store.get_application(1)["score"] is not None
    assert "Python" in payload.decode()


def test_unknown_application_is_404(app):
    assert app.dispatch("GET", "/applications/999")[0] == 404
    assert app.dispatch("POST", "/applications/999/status", {"status": "applied"})[0] == 404


def test_unknown_path_is_404(app):
    assert app.dispatch("GET", "/nope")[0] == 404


def test_static_assets_are_served(app):
    status, content_type, payload = app.dispatch("GET", "/static/app.css")
    assert status == 200
    assert content_type.startswith("text/css")
    assert b"--accent" in payload
    assert app.dispatch("GET", "/static/../store.py")[0] == 404
    assert app.dispatch("GET", "/static/missing.js")[0] == 404


def test_health_endpoint(app):
    assert app.dispatch("GET", "/health")[:2] == (200, "text/plain; charset=utf-8")


def test_json_api_lists_applications(app, seeded_store):
    seeded_store.create_application("Acme", "Role", "jd", {"score": 42, "band": "weak"}, "lexical-v1")
    status, content_type, payload = app.dispatch("GET", "/api/applications")
    assert status == 200
    assert content_type.startswith("application/json")
    rows = json.loads(payload)
    assert rows[0]["company"] == "Acme"
    assert rows[0]["analysis"]["score"] == 42


def test_html_is_escaped(app, seeded_store):
    seeded_store.create_application("<script>alert(1)</script>", "Role", "jd", None, "")
    page = body(app.dispatch("GET", "/"))
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_model_engine_failure_falls_back_and_says_so(store):
    class Broken:
        name = "model:broken"

        def analyze(self, profile, job):
            raise EngineError("could not reach the model server")

    from rolefit.engine import build_engine

    store.save_profile("A", "", "AI Engineer", "Python and PyTorch")
    fallback_app = RoleFitApp(store, Broken(), fallback_engine=build_engine("lexical"))
    status, _ctype, payload = fallback_app.dispatch(
        "POST", "/applications", {"company": "Acme", "role": "AI Engineer", "description": "Requirements:\n- Experience with Python\n"}
    )
    page = payload.decode()
    assert status == 200
    assert "Scored with the offline engine instead" in page
    assert store.get_application(1)["analysis"]["engine"] == "lexical-v1"


def test_model_engine_failure_without_fallback_shows_the_error(store):
    class Broken:
        name = "model:broken"

        def analyze(self, profile, job):
            raise EngineError("could not reach the model server")

    store.save_profile("A", "", "AI Engineer", "Python")
    broken_app = RoleFitApp(store, Broken())
    status, _ctype, payload = broken_app.dispatch(
        "POST", "/applications", {"company": "Acme", "role": "AI Engineer", "description": "Requirements:\n- Python\n"}
    )
    assert status == 200
    assert "could not reach the model server" in payload.decode()
    assert store.get_application(1)["score"] is None


def test_a_second_store_on_the_same_file_sees_the_data(store, tmp_path, engine):
    from rolefit.store import Store as StoreClass

    store.create_application("Acme", "Role", "jd", {"score": 1}, "lexical-v1")
    reopened = RoleFitApp(StoreClass(store.path), engine)
    assert "Acme" in body(reopened.dispatch("GET", "/"))
