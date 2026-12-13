"""HTML rendering. No template engine: f-strings and html.escape, so the whole UI is
readable in one file and there is nothing to learn before changing it.
"""

from __future__ import annotations

import html

from .store import STATUSES

BAND_LABEL = {"strong": "Strong fit", "moderate": "Moderate fit", "weak": "Weak fit"}


def esc(value) -> str:
    return html.escape("" if value is None else str(value))


def layout(title: str, body: str, active: str = "") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · RoleFit</title>
<link rel="stylesheet" href="/static/app.css">
</head>
<body>
<header class="topbar">
  <a class="wordmark" href="/">RoleFit</a>
  <nav>
    <a href="/" class="{'active' if active == 'apps' else ''}">Applications</a>
    <a href="/profile" class="{'active' if active == 'profile' else ''}">Profile</a>
  </nav>
  <span class="tagline">local · no account · no network</span>
</header>
<main>
{body}
</main>
<footer>
  <span>RoleFit runs on your machine. Scores come from the engine named on each analysis.</span>
</footer>
<script src="/static/app.js"></script>
</body>
</html>
"""


def score_chip(score: int | None, band: str | None) -> str:
    if score is None:
        return '<span class="chip chip-none">not scored</span>'
    return f'<span class="chip chip-{esc(band or "weak")}">{int(score)}</span>'


def dashboard(applications: list[dict], counts: dict[str, int], profile: dict, error: str = "") -> str:
    rows = []
    for app in applications:
        analysis = app.get("analysis") or {}
        rows.append(
            f"""<tr>
  <td>{score_chip(app.get('score'), analysis.get('band'))}</td>
  <td><a class="primary" href="/applications/{app['id']}">{esc(app['company'])}</a>
      <div class="muted small">{esc(app['role'])}</div></td>
  <td><span class="status status-{esc(app['status'])}">{esc(app['status'])}</span></td>
  <td class="muted small">{esc((app.get('created_at') or '')[:10])}</td>
  <td class="muted small">{esc(app.get('engine') or '')}</td>
</tr>"""
        )
    table = (
        "<table class=\"apps\"><thead><tr><th>Score</th><th>Role</th><th>Status</th>"
        "<th>Added</th><th>Engine</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
        if applications
        else '<p class="empty">No applications yet. Paste a job description below to score your first one.</p>'
    )
    profile_hint = (
        f'<p class="muted small">Scoring against <strong>{esc(profile.get("name") or "your profile")}</strong>'
        f'{", targeting " + esc(profile.get("target_roles")) if profile.get("target_roles") else ""}. '
        '<a href="/profile">Edit profile</a></p>'
        if profile.get("resume_text")
        else '<p class="notice">Your profile has no resume text yet. '
        '<a href="/profile">Add it first</a>, otherwise every score will be 0.</p>'
    )
    stats = "".join(
        f'<div class="stat"><div class="stat-value">{counts.get(status, 0)}</div>'
        f'<div class="stat-label">{esc(status)}</div></div>'
        for status in STATUSES
    )
    body = f"""
<section class="head">
  <h1>Applications</h1>
  {profile_hint}
</section>
<section class="stats">{stats}</section>
{('<p class="error">' + esc(error) + '</p>') if error else ''}
<section class="card">
  <h2>Add an application</h2>
  <form method="post" action="/applications" class="stack">
    <div class="row">
      <label>Company<input name="company" required placeholder="Acme"></label>
      <label>Role<input name="role" required placeholder="AI Engineer"></label>
    </div>
    <label>Job description<textarea name="description" rows="10" required
      placeholder="Paste the whole posting. Requirements and nice-to-haves are read separately."></textarea></label>
    <div class="row end">
      <span class="muted small">Engine: lexical (offline, deterministic)</span>
      <button type="submit">Score and save</button>
    </div>
  </form>
</section>
<section class="card">
  <h2>Your applications</h2>
  {table}
</section>
"""
    return layout("Applications", body, active="apps")


def requirement_rows(analysis: dict) -> str:
    requirements = analysis.get("requirements") or []
    if not requirements:
        return '<p class="muted small">This engine did not return per-requirement detail.</p>'
    rows = []
    for req in requirements:
        fraction = req.get("satisfied_fraction", 0)
        state = "met" if fraction >= 1 else ("partial" if fraction > 0 else "gap")
        matched = ", ".join(req.get("matched") or []) or "—"
        missing = ", ".join(req.get("missing") or []) or "—"
        rows.append(
            f"""<tr class="req-{state}">
  <td><span class="dot dot-{state}"></span></td>
  <td>{esc(req.get('text'))}<div class="muted small">{esc(req.get('evidence') or '')}</div></td>
  <td class="small">{esc(matched)}</td>
  <td class="small">{esc(missing)}</td>
  <td class="small muted">{"must" if req.get('must_have') else "nice"}</td>
</tr>"""
        )
    return (
        '<table class="requirements"><thead><tr><th></th><th>Requirement</th>'
        '<th>Covered</th><th>Missing</th><th>Weight</th></tr></thead><tbody>'
        + "".join(rows)
        + "</tbody></table>"
    )


def metric(label: str, value, suffix: str = "") -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return (
        f'<div class="metric"><div class="metric-value">{esc(value)}{suffix}</div>'
        f'<div class="metric-label">{esc(label)}</div></div>'
    )


def application_detail(app: dict, profile: dict, error: str = "") -> str:
    analysis = app.get("analysis") or {}
    band = analysis.get("band")
    score = app.get("score")
    status_options = "".join(
        f'<option value="{esc(status)}" {"selected" if status == app["status"] else ""}>{esc(status)}</option>'
        for status in STATUSES
    )
    matched = "".join(f'<span class="skill">{esc(skill)}</span>' for skill in analysis.get("matched_skills") or [])
    gaps = analysis.get("missing_skills") or []
    gap_items = "".join(
        f'<li><span class="skill skill-gap">{esc(gap["skill"])}</span>'
        f'<span class="muted small">{"must have" if gap.get("must_have") else "nice to have"}</span></li>'
        for gap in gaps
    ) or '<li class="muted small">No skill gaps against the recognised vocabulary.</li>'
    notes = "".join(f"<li>{esc(note)}</li>" for note in analysis.get("notes") or [])
    metrics = "".join(
        [
            metric("coverage", None if analysis.get("coverage") is None else round(analysis["coverage"] * 100), "%"),
            metric("title match", None if analysis.get("title_alignment") is None else round(analysis["title_alignment"] * 100), "%"),
            metric("years fit", None if analysis.get("years_fit") is None else round(analysis["years_fit"] * 100), "%"),
            metric("years asked", analysis.get("required_years")),
        ]
    )
    body = f"""
<section class="head">
  <a class="back" href="/">← All applications</a>
  <h1>{esc(app['company'])} · {esc(app['role'])}</h1>
  <p class="muted small">Added {(app.get('created_at') or '')[:10]} · engine {esc(app.get('engine') or 'n/a')}</p>
</section>
{('<p class="error">' + esc(error) + '</p>') if error else ''}
<section class="scorecard band-{esc(band or 'none')}">
  <div class="big-score">{esc(score if score is not None else '—')}</div>
  <div>
    <div class="band-label">{esc(BAND_LABEL.get(band, "Not scored"))}</div>
    <div class="metrics">{metrics}</div>
  </div>
  <form method="post" action="/applications/{app['id']}/reanalyze" class="inline">
    <button class="ghost" type="submit">Re-score</button>
  </form>
</section>
<div class="columns">
  <section class="card">
    <h2>Covered</h2>
    <div class="chips">{matched or '<span class="muted small">Nothing recognised in the resume.</span>'}</div>
    <h2>Gaps</h2>
    <ul class="gaps">{gap_items}</ul>
  </section>
  <section class="card">
    <h2>Status and notes</h2>
    <form method="post" action="/applications/{app['id']}/status" class="stack">
      <label>Status<select name="status">{status_options}</select></label>
      <button type="submit">Update status</button>
    </form>
    <form method="post" action="/applications/{app['id']}/notes" class="stack">
      <label>Notes<textarea name="notes" rows="5">{esc(app.get('notes'))}</textarea></label>
      <button type="submit">Save notes</button>
    </form>
    <form method="post" action="/applications/{app['id']}/delete"
          onsubmit="return confirm('Delete this application?')">
      <button class="danger" type="submit">Delete application</button>
    </form>
  </section>
</div>
<section class="card">
  <h2>Requirement by requirement</h2>
  {requirement_rows(analysis)}
</section>
{('<section class="card"><h2>What the score noticed</h2><ul class="notes">' + notes + '</ul></section>') if notes else ''}
<section class="card">
  <h2>Job description</h2>
  <pre class="jd">{esc(app.get('description'))}</pre>
</section>
"""
    return layout(f"{app['company']} · {app['role']}", body)


def profile_page(profile: dict, saved: bool = False) -> str:
    body = f"""
<section class="head">
  <h1>Profile</h1>
  <p class="muted small">Everything is scored against this text. Nothing is uploaded anywhere.</p>
</section>
{('<p class="notice">Saved.</p>') if saved else ''}
<section class="card">
  <form method="post" action="/profile" class="stack">
    <div class="row">
      <label>Name<input name="name" value="{esc(profile.get('name'))}" placeholder="Your name"></label>
      <label>Headline<input name="headline" value="{esc(profile.get('headline'))}"
        placeholder="AI engineer, 1.5 years, Python and LLM apps"></label>
    </div>
    <label>Target roles, comma separated
      <input name="target_roles" value="{esc(profile.get('target_roles'))}"
             placeholder="AI Engineer, ML Engineer, Data Scientist"></label>
    <label>Resume text<textarea name="resume_text" rows="18"
      placeholder="Paste the text of your resume. Bullets work better than paragraphs.">{esc(profile.get('resume_text'))}</textarea></label>
    <div class="row end"><button type="submit">Save profile</button></div>
  </form>
</section>
"""
    return layout("Profile", body, active="profile")
