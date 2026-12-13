"""A small labelled set, used to check the scoring engine stays sane.

Ten resume/job pairs, each with the band I expected before running the engine. It is
small, self-authored and drawn from the same vocabulary the engine uses, so it is a
regression check and not a benchmark: it can catch a scoring change that moves the wrong
way, and it cannot tell you the scores match what a recruiter would say.

    python -m rolefit eval
"""

from __future__ import annotations

import statistics
import time

AI_RESUME = """AI Engineer (1.5 years)
- Built RAG services in Python and FastAPI over 40k documents.
- Fine-tuned LLMs with LoRA; wrote an LLM evaluation harness in pytest.
- Trained PyTorch models and deployed them with Docker on AWS.
- Used pandas and SQL for analysis; Power BI dashboards.
"""

BACKEND_RESUME = """Backend Engineer (3 years)
- Built Java and Spring Boot services on PostgreSQL, deployed with Docker on AWS.
- Designed REST APIs, wrote unit tests, ran code review.
- Ran CI/CD on GitHub Actions, introduced Redis caching.
"""

FRONTEND_RESUME = """Frontend Engineer (2 years)
- Built product UI in TypeScript and React with Next.js.
- Owned the design system in HTML and CSS; wrote unit tests with jest.
- Worked in an agile team, did code review and technical writing.
"""

DATA_RESUME = """Data Scientist (2.5 years)
- Built churn models with Python, scikit-learn and pandas.
- Ran A/B testing and hypothesis testing for the growth team.
- Wrote SQL against PostgreSQL; shipped a recommender prototype.
"""

ANALYST_RESUME = """Business Analyst (2 years)
- Built weekly reporting in Excel and Power BI.
- Wrote SQL queries against a warehouse.
- Presented findings to stakeholders every month.
"""

CASES = [
    {
        "name": "AI resume, AI engineer role",
        "expected": "strong",
        "profile": {"resume_text": AI_RESUME, "target_roles": "AI Engineer, ML Engineer"},
        "job": {
            "role": "AI Engineer",
            "description": """Requirements:
- 1+ years of professional Python experience
- Hands-on experience with LLMs and RAG in production
- Experience with PyTorch
- Familiarity with Docker and AWS
Nice to have:
- Prompt engineering experience
""",
        },
    },
    {
        "name": "AI resume, senior MLOps role",
        "expected": "weak",
        "profile": {"resume_text": AI_RESUME, "target_roles": "AI Engineer"},
        "job": {
            "role": "Senior MLOps Engineer",
            "description": """Requirements:
- 5+ years of experience with Kubernetes and Terraform
- Must have strong MLOps and model serving experience
- Experience with Kafka and Airflow
- Deep understanding of distributed systems
""",
        },
    },
    {
        "name": "AI resume, data analyst role",
        "expected": "moderate",
        "profile": {"resume_text": AI_RESUME, "target_roles": "Data Scientist"},
        "job": {
            "role": "Data Analyst",
            "description": """Requirements:
- 2+ years of experience with SQL
- Advanced Excel and Power BI
- Experience with A/B testing and statistics
- Experience with Python for data analysis
""",
        },
    },
    {
        "name": "Backend resume, backend role",
        "expected": "strong",
        "profile": {"resume_text": BACKEND_RESUME, "target_roles": "Backend Engineer"},
        "job": {
            "role": "Backend Engineer",
            "description": """Requirements:
- 3+ years with Java and Spring Boot
- Experience with PostgreSQL and REST APIs
- Docker and AWS in production
- Unit testing and code review
""",
        },
    },
    {
        "name": "Backend resume, ML engineer role",
        "expected": "weak",
        "profile": {"resume_text": BACKEND_RESUME, "target_roles": "Backend Engineer"},
        "job": {
            "role": "Machine Learning Engineer",
            "description": """Requirements:
- 2+ years with PyTorch and deep learning
- Experience with NLP and transformer models
- Proficiency in Python
- Experience with model evaluation and MLOps
""",
        },
    },
    {
        "name": "Frontend resume, frontend role",
        "expected": "strong",
        "profile": {"resume_text": FRONTEND_RESUME, "target_roles": "Frontend Engineer"},
        "job": {
            "role": "Frontend Engineer",
            "description": """Requirements:
- 2+ years with TypeScript and React
- Strong HTML and CSS
- Experience with unit testing
- Agile team experience
""",
        },
    },
    {
        "name": "Frontend resume, AI engineer role",
        "expected": "weak",
        "profile": {"resume_text": FRONTEND_RESUME, "target_roles": "Frontend Engineer"},
        "job": {
            "role": "AI Engineer",
            "description": """Requirements:
- Proficiency in Python
- Experience with LLMs and RAG
- Experience with PyTorch
- Model evaluation experience
""",
        },
    },
    {
        "name": "Data science resume, data science role",
        "expected": "strong",
        "profile": {"resume_text": DATA_RESUME, "target_roles": "Data Scientist, ML Engineer"},
        "job": {
            "role": "Data Scientist",
            "description": """Requirements:
- 2+ years of Python experience
- Experience with scikit-learn and pandas
- Strong statistics and A/B testing background
- SQL against a production warehouse
""",
        },
    },
    {
        "name": "Data science resume, ML engineer role",
        "expected": "moderate",
        "profile": {"resume_text": DATA_RESUME, "target_roles": "Data Scientist"},
        "job": {
            "role": "ML Engineer",
            "description": """Requirements:
- 3+ years of Python
- Experience with PyTorch
- Docker and Kubernetes in production
- MLOps and model serving experience
""",
        },
    },
    {
        "name": "Analyst resume, junior data scientist role",
        "expected": "weak",
        "profile": {"resume_text": ANALYST_RESUME, "target_roles": "Data Scientist"},
        "job": {
            "role": "Junior Data Scientist",
            "description": """Requirements:
- Experience with Python and pandas
- Strong SQL
- Experience with statistics and model evaluation
- scikit-learn experience
""",
        },
    },
]


def evaluate(engine, cases=None) -> dict:
    cases = cases or CASES
    results = []
    for case in cases:
        started = time.perf_counter()
        analysis = engine.analyze(case["profile"], case["job"])
        elapsed_ms = (time.perf_counter() - started) * 1000
        results.append(
            {
                "name": case["name"],
                "expected": case["expected"],
                "band": analysis["band"],
                "score": analysis["score"],
                "ok": analysis["band"] == case["expected"],
                "ms": elapsed_ms,
                "top_gaps": [gap["skill"] for gap in analysis["missing_skills"][:3]],
            }
        )
    correct = sum(1 for row in results if row["ok"])
    return {
        "engine": getattr(engine, "name", "unknown"),
        "cases": results,
        "correct": correct,
        "total": len(results),
        "accuracy": correct / len(results),
        "median_ms": statistics.median(row["ms"] for row in results),
    }


def run_eval(verbose: bool = True) -> int:
    from .engine import build_engine

    report = evaluate(build_engine("lexical"))
    if verbose:
        print(f"engine: {report['engine']}\n")
        print(f"{'case':42s} {'expected':9s} {'got':9s} {'score':>5s}  gaps")
        for row in report["cases"]:
            mark = "ok" if row["ok"] else "MISS"
            print(
                f"{row['name']:42s} {row['expected']:9s} {row['band']:9s} {row['score']:5d}  "
                f"{mark} {', '.join(row['top_gaps'])}"
            )
        print(
            f"\nband agreement: {report['correct']}/{report['total']} "
            f"({report['accuracy']:.0%})   median scoring time: {report['median_ms']:.1f} ms"
        )
    return 0
