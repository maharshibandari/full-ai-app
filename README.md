# RoleFit

A job-application tracker that scores a job description against your resume and shows
its work: which requirements the resume covers, which it does not, and the exact resume
line behind each match.

It runs on your machine, in one command, with no account, no API key and no network. The
default scoring engine is a deterministic lexical matcher, so every score is explainable
and repeatable. A local model can be plugged in behind the same interface.

![The applications dashboard](docs/screenshot-dashboard.png)

![One application, scored requirement by requirement](docs/screenshot-application.png)

## Who it is for

Someone applying to a lot of jobs in a short window who wants three things: to know which
applications are worth their evening, to stop rewriting the same resume blindly, and to
keep one list of what they applied to and what happened. That is the workflow it
supports, and it is the workflow I used it for while building it.

## Quickstart

```
git clone <this repo> && cd full-ai-app
python -m rolefit seed        # optional: a demo profile and three scored applications
python -m rolefit             # http://127.0.0.1:8000
```

Python 3.10 or newer. No install step, no dependencies: the whole app is standard
library. The database is a SQLite file (`rolefit.db`) created next to wherever you run it.

1. Open `/profile` and paste your resume text, plus the roles you are targeting.
2. Paste a job description on the dashboard and press **Score and save**.
3. Read the breakdown, set a status, keep notes.

Other commands:

```
python -m rolefit --port 9000 --db ~/jobsearch.db    # different port and database
python -m rolefit eval                               # the labelled scoring check
python -m rolefit --engine model --model llama3.2    # score with a local model server
```

## What a score means

The score is 0-100 and comes from three parts, weighted and stated in
`rolefit/engine/lexical.py`:

| Part | Weight | How it is computed |
| --- | --- | --- |
| Skill coverage | 78% | Each requirement line in the description is weighted (2 under a requirements heading or with words like "must", 1 under "nice to have" or in a responsibilities section). Coverage is the weighted fraction of those lines the resume satisfies, skill by skill. |
| Title alignment | 12% | Token overlap between the job title and the profile's target roles. |
| Years fit | 10% | The largest "N+ years" figure in the description against the one stated in the resume. |

Bands: 75 and above is a strong fit, 50-74 moderate, below 50 weak. Nothing about the
weights was fitted to data; they are a judgement call, in one place, so they can be
argued with.

The skill vocabulary is a hand-written list of about 75 skills with aliases
(`rolefit/engine/taxonomy.py`). Matching is on word boundaries, so "ml" does not match
inside "html", and "postgres" counts as PostgreSQL.

## Numbers

Every number has the command that produces it. Measured on a 1 vCPU container, Python
3.10.12.

| Number | Command |
| --- | --- |
| 81 tests pass on Python 3.10.12 and 3.12.16 | `python -m pytest -q` |
| Band agreement with the labelled set: 9 of 10 cases (90%) | `python -m rolefit eval` |
| Median scoring time per application: 1.5 ms on 3.10, 1.1 ms on 3.12 | `python -m rolefit eval` |
| 1,621 lines of Python in the app (tests excluded) | `find rolefit -name '*.py' \| xargs wc -l \| tail -1` |
| 3 applications in the demo seed, all scored | `python -m rolefit seed` |

The eval set is ten resume/job pairs I wrote myself, with the band I expected before
running the engine. It is small, it uses the same vocabulary the engine uses, and it is a
regression check rather than a benchmark. The one case it gets wrong is worth reading:

> **"Data science resume, ML engineer role": expected moderate, scored 28 (weak).** The
> description wants PyTorch, Docker, Kubernetes and MLOps; the resume shows Python,
> scikit-learn, pandas and SQL. One overlap out of five is genuinely weak coverage, and
> the engine is not wrong so much as unable to see what I saw: a data scientist can pick
> up PyTorch and Docker. Transferable-skill reasoning is exactly what a lexical matcher
> cannot do, and this case is where that shows.

The other unflattering detail: three cases score exactly 100. The engine saturates when
the description's vocabulary is fully present in the resume, which means a 100 here says
"every recognised skill is covered", not "you will get an interview". Scores are not
calibrated against outcomes, because I have no outcome data to calibrate against.

## What is honest to say about the scoring

- It reads vocabulary, not meaning. "Built a churn model" counts as scikit-learn only if
  the word appears.
- Aliases are not implications. A resume with PyTorch still shows a gap in "Deep
  learning", because those are two entries in the list. That is visible in the screenshot
  above and it is a fair criticism of the engine.
- It cannot judge seniority, scope, or whether the work was good. A one-line bullet and a
  three-year project read the same.
- The years figure is the largest number followed by "years" anywhere in either text, so
  an unrelated phrase like "3 years of age" would fool it.
- Scores are comparable within one profile. Change the resume and old scores mean
  something different; the app does not re-score history when the profile changes.

## The model engine

`--engine model` swaps in a local OpenAI-compatible server (llama.cpp, Ollama, vLLM,
LM Studio). It sends one prompt and asks for JSON, then validates the reply: a score, the
matched skills, the gaps. It is off by default because it needs a model, and the app is
supposed to work without one.

If the model server is down or replies with something unusable, the app says so and falls
back to the lexical engine, labelling the analysis with the engine that actually ran. The
engine name is shown on every application, so a score is never ambiguous about where it
came from. The model engine returns no per-requirement breakdown; only the lexical engine
can point at a resume line.

## What would break under real load

Written plainly, because a single-user local app hides a lot:

- **One process, one SQLite file.** The server is `ThreadingHTTPServer` and every write
  takes the database write lock. A handful of concurrent submissions would serialise; a
  hundred would start returning "database is locked" after the 5 second timeout.
- **Scoring happens inside the request.** The lexical engine takes about 1.5 ms, so this
  is invisible. The model engine can take 30 seconds, and it blocks a request thread for
  the whole time. Under any real traffic that needs a queue and a job status.
- **The job description is stored and re-scanned per request.** Fine for hundreds of rows,
  wrong for a hundred thousand: no index, no pagination, and the list query reads every
  column including the full description text.
- **No migrations.** The schema is created with `CREATE TABLE IF NOT EXISTS` at startup.
  Changing a column means handling existing files by hand.
- **No auth and no TLS.** It binds to 127.0.0.1 by default for that reason. Exposing it
  is a mistake: anyone who can reach the port can read every application and your resume.
- **No backup or export.** The SQLite file is the only copy. A `sqlite3 rolefit.db .dump`
  is the escape hatch, and the app should offer it.
- **The engine does not scale in vocabulary.** A hand-curated list is fine at 75 skills.
  Beyond that it needs embeddings or a learned matcher, plus a labelled set large enough
  to measure whether a change helped.

What a production version would need, in order: Postgres instead of SQLite, scoring moved
to a background worker with job status, real migrations, pagination and search, auth with
per-user data, and an evaluation set built from real applications rather than my ten
hand-written pairs.

## What is deliberately not here

No Stripe, no login, no Docker, no React, no vector database. None of them would make the
app more useful for one person tracking their own applications, and each would add a way
for the demo to break. The interface is server-rendered HTML with one small script that
saves a status change without a reload.

## Layout

```
rolefit/
  app.py            routing, form handling, the threaded HTTP server
  store.py          SQLite: profile, applications, statuses, notes
  templates.py      HTML rendering (f-strings and html.escape, no template engine)
  engine/
    lexical.py      the default scorer: requirements, weights, evidence, bands
    model.py        optional local-model scorer behind the same interface
    taxonomy.py     the skill list and aliases
  seed.py           demo profile and three applications
  eval_cases.py     ten labelled pairs and the eval runner
  static/           app.css, app.js
samples/            a resume and a job description to paste in
docs/               screenshots
tests/              81 tests: engine, store, model engine, app, HTTP, eval, seed
```

## Licence

MIT. The demo candidate and the companies in the seed data are fictional.
