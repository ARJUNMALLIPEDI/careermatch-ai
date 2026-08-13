"""Parsing utilities shared by the training pipeline and the inference API.

Both `train.py` (offline) and the FastAPI service (online) need to turn
raw resume/job-description text into the same structured fields, so this
module has zero dependency on anything sklearn/torch related -- it is
pure Python (regex + string ops) and safe to import in either context
without pulling in heavy ML libraries at request time.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .skills_taxonomy import ALL_SKILLS, EDUCATION_KEYWORDS, EXPERIENCE_PATTERN, SKILL_TO_CATEGORY

_WHITESPACE_RE = re.compile(r"\s+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9\+\#\.\s]")
_RESPONSIBILITY_VERBS = (
    "manage", "develop", "design", "build", "lead", "own", "collaborate",
    "implement", "maintain", "analyze", "architect", "mentor", "coordinate",
    "deliver", "optimize", "support", "create", "drive", "partner", "define",
)


@dataclass
class ParsedDocument:
    """Structured view of a resume or job description."""

    raw_text: str
    clean_text: str
    skills: list[str] = field(default_factory=list)
    skill_categories: dict[str, int] = field(default_factory=dict)
    education_levels: list[str] = field(default_factory=list)
    years_experience: int | None = None
    responsibilities: list[str] = field(default_factory=list)


def normalize_text(text: str) -> str:
    """Lowercase, strip punctuation noise, collapse whitespace.

    We deliberately keep `+`, `#`, and `.` because they're meaningful in
    skill tokens like "c++", "c#", and "node.js" -- stripping them would
    silently break skill matching.
    """
    text = text.lower()
    text = _NON_ALNUM_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    return text


def extract_skills(clean_text: str) -> tuple[list[str], dict[str, int]]:
    """Match curated skill phrases against normalized text.

    Longest-phrase-first matching (ALL_SKILLS is pre-sorted by length)
    avoids partial-match noise, e.g. matching "r" inside "react" isn't
    possible since we match on word boundaries, but "machine learning"
    is checked before "machine" would ever be (machine isn't a skill
    token here, but the ordering principle generalizes).
    """
    found = []
    for skill in ALL_SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"
        if re.search(pattern, clean_text):
            found.append(skill)

    categories: dict[str, int] = {}
    for skill in found:
        cat = SKILL_TO_CATEGORY[skill]
        categories[cat] = categories.get(cat, 0) + 1

    return sorted(set(found)), categories


def extract_education(clean_text: str) -> list[str]:
    return sorted({kw for kw in EDUCATION_KEYWORDS if kw in clean_text})


def extract_years_experience(clean_text: str) -> int | None:
    matches = re.findall(EXPERIENCE_PATTERN, clean_text)
    if not matches:
        return None
    return max(int(m) for m in matches)


def extract_responsibilities(raw_text: str, max_items: int = 10) -> list[str]:
    """Pull sentence-like lines that read as responsibilities.

    Heuristic, not a learned model: split on newlines/bullets/periods,
    keep lines that start with an action verb (typical of resume bullets
    and JD responsibility lists) and are a plausible sentence length.
    This is intentionally simple and auditable rather than a black box.
    """
    candidates = re.split(r"[\n\r••]|(?<=[.!?])\s+", raw_text)
    results = []
    for line in candidates:
        line = line.strip(" -•\t")
        if not (20 <= len(line) <= 220):
            continue
        first_word = line.split(" ", 1)[0].lower().strip(".,;:")
        if first_word.startswith(_RESPONSIBILITY_VERBS):
            results.append(line)
        if len(results) >= max_items:
            break
    return results


def parse_document(raw_text: str) -> ParsedDocument:
    clean = normalize_text(raw_text)
    skills, categories = extract_skills(clean)
    return ParsedDocument(
        raw_text=raw_text,
        clean_text=clean,
        skills=skills,
        skill_categories=categories,
        education_levels=extract_education(clean),
        years_experience=extract_years_experience(clean),
        responsibilities=extract_responsibilities(raw_text),
    )
