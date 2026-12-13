"""SQLite persistence: one profile, many applications.

Each method opens its own connection, which keeps the store safe to use from the
threaded HTTP server without sharing a connection object across threads.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL DEFAULT '',
    headline TEXT NOT NULL DEFAULT '',
    target_roles TEXT NOT NULL DEFAULT '',
    resume_text TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    role TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'saved',
    notes TEXT NOT NULL DEFAULT '',
    score INTEGER,
    engine TEXT NOT NULL DEFAULT '',
    analysis TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS applications_created ON applications (created_at DESC);
"""

STATUSES = ["saved", "applied", "interviewing", "offer", "rejected"]


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=5)
        conn.row_factory = sqlite3.Row
        return conn

    # ---- profile ------------------------------------------------------------
    def get_profile(self) -> dict:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        if row is None:
            return {"name": "", "headline": "", "target_roles": "", "resume_text": "", "updated_at": ""}
        return dict(row)

    def save_profile(self, name: str, headline: str, target_roles: str, resume_text: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO profile (id, name, headline, target_roles, resume_text, updated_at)
                   VALUES (1, ?, ?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                     name = excluded.name,
                     headline = excluded.headline,
                     target_roles = excluded.target_roles,
                     resume_text = excluded.resume_text,
                     updated_at = excluded.updated_at""",
                (name, headline, target_roles, resume_text, now()),
            )

    # ---- applications -------------------------------------------------------
    def create_application(
        self, company: str, role: str, description: str, analysis: dict | None, engine: str
    ) -> int:
        stamp = now()
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO applications
                   (company, role, description, status, notes, score, engine, analysis, created_at, updated_at)
                   VALUES (?, ?, ?, 'saved', '', ?, ?, ?, ?, ?)""",
                (
                    company,
                    role,
                    description,
                    analysis["score"] if analysis else None,
                    engine,
                    json.dumps(analysis) if analysis else None,
                    stamp,
                    stamp,
                ),
            )
            return int(cursor.lastrowid)

    def update_analysis(self, application_id: int, analysis: dict, engine: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE applications SET analysis = ?, score = ?, engine = ?, updated_at = ? WHERE id = ?",
                (json.dumps(analysis), analysis["score"], engine, now(), application_id),
            )

    def get_application(self, application_id: int) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
        return self._hydrate(row) if row else None

    def list_applications(self, status: str | None = None) -> list[dict]:
        query = "SELECT * FROM applications"
        params: tuple = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY (score IS NULL), score DESC, created_at DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._hydrate(row) for row in rows]

    def set_status(self, application_id: int, status: str) -> bool:
        if status not in STATUSES:
            raise ValueError(f"unknown status: {status}")
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE applications SET status = ?, updated_at = ? WHERE id = ?",
                (status, now(), application_id),
            )
        return cursor.rowcount > 0

    def set_notes(self, application_id: int, notes: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE applications SET notes = ?, updated_at = ? WHERE id = ?",
                (notes, now(), application_id),
            )
        return cursor.rowcount > 0

    def delete_application(self, application_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM applications WHERE id = ?", (application_id,))
        return cursor.rowcount > 0

    def counts_by_status(self) -> dict[str, int]:
        counts = {status: 0 for status in STATUSES}
        with self._connect() as conn:
            for row in conn.execute("SELECT status, COUNT(*) AS n FROM applications GROUP BY status"):
                counts[row["status"]] = row["n"]
        return counts

    @staticmethod
    def _hydrate(row: sqlite3.Row) -> dict:
        record = dict(row)
        record["analysis"] = json.loads(record["analysis"]) if record.get("analysis") else None
        return record
