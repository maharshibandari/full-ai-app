"""The HTTP layer: routing, form handling, and the server that serves it.

Standard library only. `RoleFitApp.dispatch` is a pure function of (method, path, form),
which is what the tests call directly; `make_server` wraps it in a threaded HTTP server.
"""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import templates
from .engine.model import EngineError
from .store import STATUSES, Store

STATIC_DIR = Path(__file__).with_name("static")
STATIC_TYPES = {".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8"}
APPLICATION_PATH = re.compile(r"^/applications/(\d+)(?:/(status|notes|reanalyze|delete))?$")


class RoleFitApp:
    def __init__(self, store: Store, engine, fallback_engine=None) -> None:
        self.store = store
        self.engine = engine
        self.fallback_engine = fallback_engine

    # ---- routing ------------------------------------------------------------
    def dispatch(self, method: str, path: str, form: dict | None = None) -> tuple[int, str, bytes]:
        form = form or {}
        if method == "GET":
            return self._get(path)
        if method == "POST":
            return self._post(path, form)
        return self._html(405, templates.layout("Not allowed", "<p class='error'>Method not allowed.</p>"))

    def _get(self, path: str) -> tuple[int, str, bytes]:
        if path == "/":
            return self._html(200, self._dashboard())
        if path == "/profile":
            return self._html(200, templates.profile_page(self.store.get_profile()))
        if path == "/health":
            return 200, "text/plain; charset=utf-8", b"ok\n"
        if path == "/api/applications":
            payload = self.store.list_applications()
            return 200, "application/json; charset=utf-8", json.dumps(payload).encode()
        if path.startswith("/static/"):
            return self._static(path)
        match = APPLICATION_PATH.match(path)
        if match and match.group(2) is None:
            application = self.store.get_application(int(match.group(1)))
            if application is None:
                return self._html(404, templates.layout("Not found", "<p class='error'>No such application.</p>"))
            return self._html(200, templates.application_detail(application, self.store.get_profile()))
        if match and match.group(2) == "reanalyze":
            return self._html(405, templates.layout("Not allowed", "<p class='error'>POST to re-score.</p>"))
        return self._html(404, templates.layout("Not found", "<p class='error'>Page not found.</p>"))

    def _post(self, path: str, form: dict) -> tuple[int, str, bytes]:
        if path == "/profile":
            self.store.save_profile(
                form.get("name", "").strip(),
                form.get("headline", "").strip(),
                form.get("target_roles", "").strip(),
                form.get("resume_text", "").strip(),
            )
            return self._html(200, templates.profile_page(self.store.get_profile(), saved=True))
        if path == "/applications":
            return self._create(form)
        match = APPLICATION_PATH.match(path)
        if not match:
            return self._html(404, templates.layout("Not found", "<p class='error'>Page not found.</p>"))
        application_id = int(match.group(1))
        action = match.group(2)
        if self.store.get_application(application_id) is None:
            return self._html(404, templates.layout("Not found", "<p class='error'>No such application.</p>"))
        if action == "status":
            status = form.get("status", "")
            if status not in STATUSES:
                return self._html(400, templates.layout("Bad request", "<p class='error'>Unknown status.</p>"))
            self.store.set_status(application_id, status)
            return self._redirect(f"/applications/{application_id}")
        if action == "notes":
            self.store.set_notes(application_id, form.get("notes", ""))
            return self._redirect(f"/applications/{application_id}")
        if action == "reanalyze":
            return self._reanalyze(application_id)
        if action == "delete":
            self.store.delete_application(application_id)
            return self._redirect("/")
        return self._html(404, templates.layout("Not found", "<p class='error'>Page not found.</p>"))

    # ---- actions ------------------------------------------------------------
    def _create(self, form: dict) -> tuple[int, str, bytes]:
        company = form.get("company", "").strip()
        role = form.get("role", "").strip()
        description = form.get("description", "").strip()
        if not (company and role and description):
            return self._html(400, self._dashboard(error="Company, role and job description are all required."))
        profile = self.store.get_profile()
        analysis, engine_name, error = self._analyze(profile, {"company": company, "role": role, "description": description})
        application_id = self.store.create_application(company, role, description, analysis, engine_name)
        if error:
            application = self.store.get_application(application_id)
            return self._html(200, templates.application_detail(application, profile, error=error))
        return self._redirect(f"/applications/{application_id}")

    def _reanalyze(self, application_id: int) -> tuple[int, str, bytes]:
        application = self.store.get_application(application_id)
        profile = self.store.get_profile()
        analysis, engine_name, error = self._analyze(profile, application)
        if analysis:
            self.store.update_analysis(application_id, analysis, engine_name)
        updated = self.store.get_application(application_id)
        return self._html(200, templates.application_detail(updated, profile, error=error))

    def _analyze(self, profile: dict, job: dict) -> tuple[dict | None, str, str]:
        try:
            return self.engine.analyze(profile, job), self.engine.name, ""
        except EngineError as exc:
            if self.fallback_engine is None:
                return None, self.engine.name, str(exc)
            analysis = self.fallback_engine.analyze(profile, job)
            return analysis, self.fallback_engine.name, f"{exc} Scored with the offline engine instead."

    def _dashboard(self, error: str = "") -> str:
        return templates.dashboard(
            self.store.list_applications(),
            self.store.counts_by_status(),
            self.store.get_profile(),
            error=error,
        )

    # ---- helpers ------------------------------------------------------------
    @staticmethod
    def _html(status: int, body: str) -> tuple[int, str, bytes]:
        return status, "text/html; charset=utf-8", body.encode()

    @staticmethod
    def _redirect(location: str) -> tuple[int, str, bytes]:
        return 303, f"text/plain; charset=utf-8", location.encode()

    def _static(self, path: str) -> tuple[int, str, bytes]:
        name = path[len("/static/") :]
        if "/" in name or ".." in name:
            return self._html(404, templates.layout("Not found", "<p class='error'>Page not found.</p>"))
        target = STATIC_DIR / name
        if not target.is_file():
            return self._html(404, templates.layout("Not found", "<p class='error'>Page not found.</p>"))
        content_type = STATIC_TYPES.get(target.suffix, "application/octet-stream")
        return 200, content_type, target.read_bytes()


def make_handler(app: RoleFitApp):
    class Handler(BaseHTTPRequestHandler):
        server_version = "RoleFit"
        protocol_version = "HTTP/1.1"

        def _respond(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            if status == 303:
                # A redirect carries its target in the body of the dispatch result and no payload.
                self.send_header("Location", body.decode())
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler naming
            path = urlsplit(self.path).path
            self._respond(*app.dispatch("GET", path))

        def do_POST(self) -> None:  # noqa: N802
            path = urlsplit(self.path).path
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length).decode("utf-8") if length else ""
            form = {key: values[0] for key, values in parse_qs(raw, keep_blank_values=True).items()}
            self._respond(*app.dispatch("POST", path, form))

        def log_message(self, fmt: str, *args) -> None:
            # Keep the console readable: one line per request, no timestamp noise.
            print(f"{self.address_string()} {fmt % args}")

    return Handler


def make_server(app: RoleFitApp, host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(app))
    server.daemon_threads = True
    return server
