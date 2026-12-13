"""Demo data: a sample profile and three applications.

This exists so a new clone has something to look at, and so the screenshots in docs/
show a real running app. The candidate here is fictional; it is not anyone's resume.
"""

from __future__ import annotations

from .store import Store

DEMO_PROFILE = {
    "name": "Sample Candidate",
    "headline": "AI engineer, 1.5 years, Python and LLM applications",
    "target_roles": "AI Engineer, ML Engineer, Data Scientist",
    "resume_text": """AI Engineer, Loop Systems (2024 - 2026, 1.5 years)
- Built a retrieval augmented generation (RAG) service in Python and FastAPI over 40k support documents; cut average answer time from 9s to 3s.
- Fine-tuned a small LLM with LoRA for ticket tagging; F1 0.71 against a 0.58 keyword baseline.
- Wrote an LLM evaluation harness with pytest covering 220 labelled prompts; caught two regressions before release.
- Trained PyTorch models for text classification and shipped them behind a REST API.
- Containerised the stack with Docker and ran it on AWS Lambda and S3.
- Used pandas and SQL for weekly reporting; built dashboards in Power BI.

Data analyst intern, Kestrel Analytics (2023 - 2024)
- Analysed 1.2M support rows in SQL and pandas; found a churn driver worth 4% of revenue.
- Automated a weekly report with Python and matplotlib, saving 6 hours a week.

Skills: Python, PyTorch, scikit-learn, pandas, NumPy, SQL, FastAPI, Docker, AWS, Git, pytest
B.Tech Computer Science, 2023
""",
}

DEMO_APPLICATIONS = [
    {
        "company": "Northwind Labs",
        "role": "AI Engineer",
        "description": """About us
Northwind Labs builds retrieval products for support teams.

What you'll do
- Build retrieval augmented generation (RAG) pipelines over customer documents
- Own prompt engineering and evaluation for the assistant
- Ship Python services with FastAPI

Requirements:
- 1+ years of professional Python experience
- Hands-on experience with LLMs and RAG in production
- Experience with PyTorch or another deep learning framework
- Familiarity with Docker and deploying to AWS
- Strong written communication skills

Nice to have:
- Experience with fine-tuning and LoRA
- Familiarity with pytest and CI/CD
""",
    },
    {
        "company": "Helio Systems",
        "role": "ML Engineer",
        "description": """Helio Systems runs forecasting for energy traders.

Responsibilities
- Own model training pipelines end to end
- Deploy and monitor models in production
- Partner with data engineers on feature pipelines

Requirements:
- 3+ years of experience with Python and PyTorch
- Experience with Kubernetes and Terraform
- Strong SQL and data pipeline experience with Airflow
- Experience with MLOps tooling and model monitoring
- Must have worked on distributed systems

Nice to have:
- Kafka experience
- Computer vision background
""",
    },
    {
        "company": "Kestrel Analytics",
        "role": "Data Analyst",
        "description": """We are hiring a data analyst for our growth team.

Requirements:
- 2+ years of experience with SQL
- Advanced Excel and Power BI
- Experience with A/B testing and statistics
- Strong stakeholder communication skills
- Experience with Python for data analysis

Nice to have:
- dbt experience
- Experience with Tableau
""",
    },
]


def seed_demo(store: Store, engine) -> int:
    store.save_profile(**DEMO_PROFILE)
    profile = store.get_profile()
    for application in DEMO_APPLICATIONS:
        analysis = engine.analyze(profile, application)
        application_id = store.create_application(
            application["company"], application["role"], application["description"], analysis, engine.name
        )
        if application["company"] == "Northwind Labs":
            store.set_status(application_id, "interviewing")
            store.set_notes(application_id, "Recruiter screen done. Take-home is a small RAG service, due Friday.")
        elif application["company"] == "Helio Systems":
            store.set_status(application_id, "applied")
    return len(DEMO_APPLICATIONS)
