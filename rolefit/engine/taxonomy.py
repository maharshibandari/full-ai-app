"""The skill vocabulary the lexical engine matches on.

Each entry is (canonical name, aliases). Aliases are matched case-insensitively on word
boundaries. This list is deliberately hand-curated and small: it covers what an
early-career AI/ML and backend job description in 2026 tends to ask for, and nothing
outside it will be recognised. That limit is the point of the honest section in the
README.
"""

from __future__ import annotations

SKILLS: list[tuple[str, list[str]]] = [
    # Languages
    ("Python", ["python"]),
    ("JavaScript", ["javascript", "js", "node.js", "nodejs", "node"]),
    ("TypeScript", ["typescript"]),
    ("Java", ["java"]),
    ("C++", ["c++", "cpp"]),
    ("C#", ["c#", ".net"]),
    ("Rust", ["rust"]),
    ("SQL", ["sql", "t-sql", "plsql"]),
    ("Bash", ["bash", "shell scripting"]),
    ("HTML/CSS", ["html", "css"]),
    # ML and data
    ("PyTorch", ["pytorch", "torch"]),
    ("TensorFlow", ["tensorflow", "keras"]),
    ("scikit-learn", ["scikit-learn", "sklearn", "scikit learn"]),
    ("pandas", ["pandas"]),
    ("NumPy", ["numpy"]),
    ("Machine learning", ["machine learning", "ml models", "supervised learning", "ml"]),
    ("Deep learning", ["deep learning", "neural networks", "neural nets"]),
    ("NLP", ["nlp", "natural language processing", "text classification"]),
    ("Computer vision", ["computer vision", "opencv", "image classification"]),
    ("LLMs", ["llm", "llms", "large language model", "large language models", "gpt", "transformer models"]),
    ("Prompt engineering", ["prompt engineering", "prompt design", "prompting"]),
    ("RAG", ["rag", "retrieval augmented generation", "retrieval-augmented generation", "vector search", "embeddings"]),
    ("Fine-tuning", ["fine-tuning", "fine tuning", "lora", "peft"]),
    ("Model evaluation", ["model evaluation", "eval harness", "evaluation harness", "benchmarking models", "llm evaluation"]),
    ("MLOps", ["mlops", "model deployment", "model serving"]),
    ("Data analysis", ["data analysis", "data analytics", "exploratory data analysis", "eda"]),
    ("Data visualisation", ["data visualisation", "data visualization", "matplotlib", "plotly", "power bi", "tableau"]),
    ("Statistics", ["statistics", "statistical", "a/b testing", "hypothesis testing"]),
    ("Feature engineering", ["feature engineering", "feature pipelines"]),
    ("Recommender systems", ["recommender", "recommendation systems", "ranking systems"]),
    ("Reinforcement learning", ["reinforcement learning", "rlhf"]),
    # Backend and infra
    ("FastAPI", ["fastapi"]),
    ("Flask", ["flask"]),
    ("Django", ["django"]),
    ("REST APIs", ["rest api", "rest apis", "restful", "http api"]),
    ("GraphQL", ["graphql"]),
    ("PostgreSQL", ["postgresql", "postgres"]),
    ("MongoDB", ["mongodb", "mongo"]),
    ("Redis", ["redis"]),
    ("SQLite", ["sqlite"]),
    ("Docker", ["docker", "containerisation", "containerization"]),
    ("Kubernetes", ["kubernetes", "k8s"]),
    ("AWS", ["aws", "amazon web services", "s3", "lambda", "sagemaker", "ec2"]),
    ("GCP", ["gcp", "google cloud", "bigquery", "vertex ai"]),
    ("Azure", ["azure"]),
    ("Linux", ["linux", "unix"]),
    ("Git", ["git", "github", "gitlab"]),
    ("CI/CD", ["ci/cd", "cicd", "continuous integration", "github actions", "jenkins"]),
    ("Terraform", ["terraform", "infrastructure as code", "iac"]),
    ("Kafka", ["kafka", "event streaming"]),
    ("Airflow", ["airflow", "dbt", "data pipelines", "etl"]),
    ("Microservices", ["microservices", "service-oriented"]),
    ("gRPC", ["grpc", "protobuf"]),
    ("WebSockets", ["websocket", "websockets"]),
    ("React", ["react", "react.js", "reactjs"]),
    ("Next.js", ["next.js", "nextjs"]),
    ("Vue", ["vue", "vue.js", "vuejs"]),
    ("Spring", ["spring boot", "spring"]),
    ("Spreadsheets", ["excel", "google sheets", "spreadsheet", "spreadsheets"]),
    # Product and collaboration
    ("System design", ["system design", "distributed systems", "architecture design"]),
    ("Unit testing", ["unit testing", "unit tests", "pytest", "test coverage", "tdd"]),
    ("Code review", ["code review", "pull requests", "pair programming"]),
    ("Agile", ["agile", "scrum", "kanban", "sprint"]),
    ("Technical writing", ["technical writing", "documentation", "design docs"]),
    ("Stakeholder communication", ["stakeholder", "cross-functional", "communication skills"]),
    ("Product sense", ["product sense", "product thinking", "user research"]),
    ("Mentoring", ["mentoring", "mentor", "coaching", "onboarding engineers"]),
    ("Open source", ["open source", "open-source"]),
    ("Startup experience", ["startup", "early-stage", "zero to one", "0 to 1"]),
]

# Skills that, when a job description asks for them, are hard to fake and worth flagging
# as gaps loudly.
HIGH_SIGNAL = {
    "Python",
    "PyTorch",
    "TensorFlow",
    "LLMs",
    "RAG",
    "Machine learning",
    "SQL",
    "Docker",
    "AWS",
    "FastAPI",
}
