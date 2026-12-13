"""The real thing: a threaded HTTP server on an ephemeral port, driven over sockets."""

from __future__ import annotations

import json
import threading
import urllib.parse
import urllib.request

import pytest

from rolefit.app import make_server


@pytest.fixture()
def live_server(app):
    server = make_server(app, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def get(url: str) -> tuple[int, str]:
    with urllib.request.urlopen(url, timeout=10) as response:
        return response.status, response.read().decode()


def post(url: str, form: dict) -> tuple[int, str]:
    data = urllib.parse.urlencode(form).encode()
    request = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.status, response.read().decode()


def test_home_page_over_http(live_server):
    status, page = get(live_server + "/")
    assert status == 200
    assert "RoleFit" in page


def test_css_is_served_with_the_right_type(live_server):
    with urllib.request.urlopen(live_server + "/static/app.css", timeout=10) as response:
        assert response.headers["Content-Type"].startswith("text/css")


def test_the_full_flow_creates_scores_and_updates(live_server, seeded_store):
    post(live_server + "/profile", {
        "name": "Test", "headline": "AI", "target_roles": "AI Engineer",
        "resume_text": "Python, PyTorch, Docker, RAG pipelines",
    })
    # urllib follows the 303, so a successful create lands on the detail page.
    status, page = post(live_server + "/applications", {
        "company": "Acme", "role": "AI Engineer",
        "description": "Requirements:\n- Experience with Python and PyTorch\n- Docker\n",
    })
    assert status == 200
    assert "Acme" in page
    assert "Requirement by requirement" in page

    status, page = post(live_server + "/applications/1/status", {"status": "interviewing"})
    assert status == 200
    assert "interviewing" in page

    status, payload = get(live_server + "/api/applications")
    rows = json.loads(payload)
    assert rows[0]["status"] == "interviewing"
    assert rows[0]["score"] > 0


def test_health_check(live_server):
    assert get(live_server + "/health") == (200, "ok\n")
