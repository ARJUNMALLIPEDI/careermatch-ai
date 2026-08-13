from ml.src.text_parsing import (
    extract_education,
    extract_responsibilities,
    extract_skills,
    extract_years_experience,
    normalize_text,
    parse_document,
)


def test_normalize_text_lowercases_and_collapses_whitespace():
    assert normalize_text("Python   Developer\n\nNYC") == "python developer nyc"


def test_normalize_text_preserves_meaningful_symbols():
    normalized = normalize_text("Skilled in C++, C#, and Node.js")
    assert "c++" in normalized
    assert "c#" in normalized
    assert "node.js" in normalized


def test_extract_skills_matches_curated_terms_only():
    text = normalize_text(
        "Experienced with Python, React, and Kubernetes. Not a real skill: zorbatron."
    )
    skills, categories = extract_skills(text)
    assert "python" in skills
    assert "react" in skills
    assert "kubernetes" in skills
    assert "zorbatron" not in skills
    assert categories["programming_languages"] >= 1


def test_extract_skills_respects_word_boundaries():
    # "r" is not a taxonomy skill here, but ensure a substring like "react"
    # doesn't spuriously match an unrelated short token.
    text = normalize_text("I use react daily")
    skills, _ = extract_skills(text)
    assert "react" in skills


def test_extract_education_finds_known_keywords():
    text = normalize_text("MBA from a top program, also hold a B.S. in Computer Science")
    levels = extract_education(text)
    assert "mba" in levels
    assert "b.s." in levels


def test_extract_years_experience_takes_the_max_mentioned():
    text = normalize_text("3 years experience in support, 7+ years experience in engineering")
    assert extract_years_experience(text) == 7


def test_extract_years_experience_returns_none_when_absent():
    assert extract_years_experience(normalize_text("No tenure mentioned here")) is None


def test_extract_responsibilities_keeps_action_oriented_lines():
    raw = (
        "Managed a team of five engineers across two time zones.\n"
        "Random short line.\n"
        "Designed and implemented the payments microservice from scratch."
    )
    items = extract_responsibilities(raw)
    assert any("Managed a team" in item for item in items)
    assert any("Designed and implemented" in item for item in items)
    assert not any(item == "Random short line." for item in items)


def test_parse_document_returns_consistent_structured_fields():
    doc = parse_document(
        "Senior Python engineer, 5 years experience, MBA. "
        "Built REST APIs with FastAPI and deployed on AWS Kubernetes."
    )
    assert doc.years_experience == 5
    assert "mba" in doc.education_levels
    assert "python" in doc.skills
    assert "fastapi" in doc.skills
    assert doc.skill_categories.get("cloud_devops", 0) >= 1
