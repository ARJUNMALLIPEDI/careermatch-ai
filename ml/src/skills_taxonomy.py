"""A curated skills taxonomy used for deterministic skill extraction.

Why not just use spaCy NER or an LLM here? Two reasons:
  1. Off-the-shelf NER models are not trained to recognize "skills" as an
     entity type, so precision on this task is poor out of the box.
  2. A curated, explainable list means every matched/missing skill shown
     to the user is traceable to a fixed dictionary term, not a model's
     black-box judgment -- important for a feature that literally exists
     to explain *why* a match score is what it is.

The list is intentionally organized by domain so `text_parsing.py` can
also report a coarse "skill category" breakdown (e.g. "3 cloud skills
matched"). It is not exhaustive; extending it is the primary way to
improve extraction recall without retraining anything.
"""

SKILLS_TAXONOMY: dict[str, list[str]] = {
    "programming_languages": [
        "python", "java", "javascript", "typescript", "c++", "c#", "go", "golang",
        "rust", "ruby", "php", "scala", "kotlin", "swift", "r", "matlab", "sql",
        "bash", "shell scripting", "perl",
    ],
    "ml_ai": [
        "machine learning", "deep learning", "nlp", "natural language processing",
        "computer vision", "scikit-learn", "sklearn", "tensorflow", "pytorch",
        "keras", "xgboost", "lightgbm", "random forest", "logistic regression",
        "neural networks", "transformers", "bert", "llm", "large language models",
        "reinforcement learning", "shap", "feature engineering", "model deployment",
        "mlops", "hugging face", "opencv",
    ],
    "data": [
        "pandas", "numpy", "data analysis", "data visualization", "data cleaning",
        "etl", "data pipeline", "spark", "pyspark", "hadoop", "airflow", "kafka",
        "tableau", "power bi", "excel", "statistics", "a/b testing", "data mining",
        "big data", "dbt", "snowflake", "redshift",
    ],
    "web_backend": [
        "django", "flask", "fastapi", "node.js", "express", "spring boot",
        "rest api", "graphql", "microservices", "grpc", "asp.net",
    ],
    "web_frontend": [
        "react", "angular", "vue", "html", "css", "tailwind", "next.js",
        "redux", "webpack", "sass", "responsive design",
    ],
    "databases": [
        "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "sqlite",
        "cassandra", "dynamodb", "oracle", "nosql",
    ],
    "cloud_devops": [
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ci/cd",
        "jenkins", "github actions", "ansible", "linux", "nginx", "cloudformation",
        "lambda", "ec2", "s3", "cloudwatch",
    ],
    "soft_skills": [
        "communication", "leadership", "teamwork", "problem solving",
        "project management", "agile", "scrum", "stakeholder management",
        "mentoring", "cross-functional collaboration",
    ],
    "tools": [
        "git", "github", "gitlab", "jira", "confluence", "postman", "figma",
        "vs code", "jupyter",
    ],
}

# Flat lookup: normalized skill string -> category, built once at import time.
SKILL_TO_CATEGORY: dict[str, str] = {
    skill: category
    for category, skills in SKILLS_TAXONOMY.items()
    for skill in skills
}

ALL_SKILLS: list[str] = sorted(SKILL_TO_CATEGORY.keys(), key=len, reverse=True)

EDUCATION_KEYWORDS = [
    "phd", "ph.d", "doctorate", "master's", "masters", "m.s.", "msc", "mba",
    "bachelor's", "bachelors", "b.s.", "bsc", "b.tech", "b.e.", "associate degree",
    "high school diploma",
]

EXPERIENCE_PATTERN = r"(\d{1,2})\+?\s*(?:-\s*\d{1,2}\s*)?years?\s+(?:of\s+)?experience"
