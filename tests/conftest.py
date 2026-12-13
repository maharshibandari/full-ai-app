import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rolefit.app import RoleFitApp  # noqa: E402
from rolefit.engine import build_engine  # noqa: E402
from rolefit.store import Store  # noqa: E402

PROFILE = {
    "name": "Test Candidate",
    "headline": "AI engineer",
    "target_roles": "AI Engineer, ML Engineer",
    "resume_text": """AI Engineer with 1.5 years of experience.
- Built RAG pipelines in Python and FastAPI.
- Trained PyTorch models and shipped them with Docker on AWS.
- Wrote pytest unit tests and used pandas and SQL for analysis.
""",
}

JOB = {
    "company": "Northwind Labs",
    "role": "AI Engineer",
    "description": """Requirements:
- 1+ years of experience with Python
- Experience with RAG and LLMs
- PyTorch experience
Nice to have:
- Kubernetes
""",
}


@pytest.fixture()
def store(tmp_path) -> Store:
    return Store(tmp_path / "rolefit.db")


@pytest.fixture()
def engine():
    return build_engine("lexical")


@pytest.fixture()
def app(store, engine) -> RoleFitApp:
    return RoleFitApp(store, engine)


@pytest.fixture()
def seeded_store(store) -> Store:
    store.save_profile(**PROFILE)
    return store
