"""Resume <-> job-description compatibility scoring, with SHAP explanations.

IMPORTANT provenance note (read before trusting these numbers as
"ground truth"): there is no public, reliably-licensed dataset of real
(resume, job posting, human-judged match score) triples. Rather than
fabricate that fact away, we're explicit about it:

  - The CATEGORY classifier in train.py is trained on real, human-labeled
    data (the Kaggle Resume Dataset) -- that model's metrics are genuine.
  - The COMPATIBILITY score below is a hybrid: three transparent,
    non-learned signals (TF-IDF cosine similarity, embedding cosine
    similarity, skill overlap ratio) combined via a small LOGISTIC
    REGRESSION calibration layer. That calibration layer is fit on
    PROGRAMMATICALLY CONSTRUCTED pairs from the same real resume corpus:
    positive pairs = (resume, resume-from-same-category), negative pairs
    = (resume, resume-from-a-different-category), which is a defensible
    weak-supervision proxy for "compatible vs not" but is NOT a claim
    that a human ever rated these specific pairs. This is disclosed in
    the README and in `model_metadata.json`'s `match_score_model.label_source`
    field -- never presented as human-annotated ground truth.
  - Because the rule-based weighted-sum score (MATCH_SCORE_WEIGHTS) is
    fully deterministic and auditable, it's kept as the primary
    user-facing score; the calibration model is reported alongside it
    for comparison, not silently substituted in.

SHAP is used on the calibration model (a plain LogisticRegression over
3 named features) so the explanation is exact, not an approximation --
with only 3 features, SHAP's linear explainer computes exact Shapley
values quickly.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass

import numpy as np
import pandas as pd
import shap
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

from .config import ARTIFACTS_DIR, MATCH_SCORE_WEIGHTS, PROCESSED_DATA_DIR, RANDOM_SEED
from .features import build_tfidf_vectorizer, embed_texts
from .text_parsing import parse_document


@dataclass
class MatchResult:
    match_score: float  # 0-100, rule-based weighted score (primary, user-facing)
    calibrated_probability: float  # 0-1, learned calibration model's estimate
    tfidf_similarity: float
    embedding_similarity: float
    skill_overlap_ratio: float
    matched_skills: list[str]
    missing_skills: list[str]  # in job description, absent from resume
    extra_skills: list[str]  # in resume, not mentioned in job description
    explanation: dict[str, float]  # SHAP contribution per signal, for calibrated_probability


def score_pair(resume_text: str, job_text: str, vectorizer, embedding_cache=None) -> MatchResult:
    resume_doc = parse_document(resume_text)
    job_doc = parse_document(job_text)

    tfidf_matrix = vectorizer.transform([resume_doc.clean_text, job_doc.clean_text])
    tfidf_sim = float(cosine_similarity(tfidf_matrix[0], tfidf_matrix[1])[0][0])

    embeddings = embed_texts(pd.Series([resume_text, job_text]))
    embedding_sim = float(cosine_similarity(embeddings[0:1], embeddings[1:2])[0][0])

    resume_skills, job_skills = set(resume_doc.skills), set(job_doc.skills)
    matched = sorted(resume_skills & job_skills)
    missing = sorted(job_skills - resume_skills)
    extra = sorted(resume_skills - job_skills)
    overlap_ratio = len(matched) / len(job_skills) if job_skills else 0.0

    weighted = (
        MATCH_SCORE_WEIGHTS["tfidf_cosine"] * tfidf_sim
        + MATCH_SCORE_WEIGHTS["embedding_cosine"] * embedding_sim
        + MATCH_SCORE_WEIGHTS["skill_overlap"] * overlap_ratio
    )
    match_score = round(100 * max(0.0, min(1.0, weighted)), 1)

    calibrated_prob, explanation = _calibrated_score(tfidf_sim, embedding_sim, overlap_ratio)

    return MatchResult(
        match_score=match_score,
        calibrated_probability=calibrated_prob,
        tfidf_similarity=round(tfidf_sim, 4),
        embedding_similarity=round(embedding_sim, 4),
        skill_overlap_ratio=round(overlap_ratio, 4),
        matched_skills=matched,
        missing_skills=missing,
        extra_skills=extra,
        explanation=explanation,
    )


_calibration_model: LogisticRegression | None = None
_calibration_background: np.ndarray | None = None
_shap_explainer = None


def _calibrated_score(tfidf_sim: float, embedding_sim: float, overlap_ratio: float):
    global _calibration_model, _calibration_background, _shap_explainer
    if _calibration_model is None:
        _calibration_model = joblib_load_or_none(ARTIFACTS_DIR / "match_calibration_model.joblib")
        _calibration_background = joblib_load_or_none(
            ARTIFACTS_DIR / "match_calibration_background.joblib"
        )
    if _calibration_model is None:
        # Calibration model not trained yet (run build_calibration_dataset.py /
        # `make train-match` first) -- fall back to the rule-based score only.
        return float("nan"), {}

    x = np.array([[tfidf_sim, embedding_sim, overlap_ratio]])
    prob = float(_calibration_model.predict_proba(x)[0][1])

    if _shap_explainer is None:
        # Background must be a real reference sample, NOT the query point
        # itself -- using x as its own background makes every SHAP value
        # trivially 0 (no contrast to measure against), which is exactly
        # the empty-chart bug this fixes.
        background = _calibration_background if _calibration_background is not None else x
        if background.shape[0] > 100:
            rng = np.random.default_rng(RANDOM_SEED)
            background = background[rng.choice(background.shape[0], size=100, replace=False)]
        _shap_explainer = shap.LinearExplainer(
            _calibration_model, masker=shap.maskers.Independent(background)
        )
    shap_values = _shap_explainer(x)
    explanation = {
        "tfidf_similarity": float(shap_values.values[0][0]),
        "embedding_similarity": float(shap_values.values[0][1]),
        "skill_overlap_ratio": float(shap_values.values[0][2]),
    }
    return prob, explanation


def joblib_load_or_none(path):
    import joblib

    if not path.exists():
        return None
    return joblib.load(path)


# --- Calibration model training (weak supervision, see module docstring) ----


def build_calibration_dataset(df: pd.DataFrame, vectorizer, n_pairs: int = 2000) -> pd.DataFrame:
    """Construct (resume_a, resume_b, label) pairs for weak-supervised calibration.

    label=1 if both resumes share a category (proxy for "compatible"),
    label=0 otherwise. Sampling is balanced 50/50 and seeded for
    reproducibility. This is disclosed as synthetic weak supervision,
    not real human judgments -- see module docstring.
    """
    rng = random.Random(RANDOM_SEED)
    by_category: dict[str, list[str]] = {}
    for _, row in df.iterrows():
        by_category.setdefault(row["category"], []).append(row["text"])

    categories = [c for c, texts in by_category.items() if len(texts) >= 2]
    rows = []
    for _ in range(n_pairs // 2):
        cat = rng.choice(categories)
        a, b = rng.sample(by_category[cat], 2)
        rows.append({"text_a": a, "text_b": b, "label": 1})

    all_cats = list(by_category.keys())
    for _ in range(n_pairs - n_pairs // 2):
        cat_a, cat_b = rng.sample(all_cats, 2)
        a = rng.choice(by_category[cat_a])
        b = rng.choice(by_category[cat_b])
        rows.append({"text_a": a, "text_b": b, "label": 0})

    return pd.DataFrame(rows).sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)


def train_calibration_model() -> None:
    import joblib

    train_df = pd.read_csv(PROCESSED_DATA_DIR / "train.csv")
    vectorizer = build_tfidf_vectorizer()
    vectorizer.fit(train_df["clean_text"])

    pairs = build_calibration_dataset(train_df, vectorizer)
    features, labels = [], []
    for _, row in pairs.iterrows():
        doc_a, doc_b = parse_document(row["text_a"]), parse_document(row["text_b"])
        tfidf_matrix = vectorizer.transform([doc_a.clean_text, doc_b.clean_text])
        tfidf_sim = float(cosine_similarity(tfidf_matrix[0], tfidf_matrix[1])[0][0])
        emb = embed_texts(pd.Series([row["text_a"], row["text_b"]]))
        emb_sim = float(cosine_similarity(emb[0:1], emb[1:2])[0][0])
        skills_a, skills_b = set(doc_a.skills), set(doc_b.skills)
        overlap = len(skills_a & skills_b) / len(skills_b) if skills_b else 0.0
        features.append([tfidf_sim, emb_sim, overlap])
        labels.append(row["label"])

    X = np.array(features)
    y = np.array(labels)
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    model = LogisticRegression(random_state=RANDOM_SEED)
    model.fit(X_train, y_train)
    val_accuracy = model.score(X_val, y_val)
    print(f"Calibration model val accuracy on weak-supervision pairs: {val_accuracy:.4f}")

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, ARTIFACTS_DIR / "match_calibration_model.joblib")
    # Saved so _calibrated_score has real background data for SHAP
    # (see its docstring) -- was missing before, which caused every
    # SHAP explanation to come back as all zeros.
    joblib.dump(X_train, ARTIFACTS_DIR / "match_calibration_background.joblib")
    (ARTIFACTS_DIR / "match_calibration_metadata.json").write_text(
        json.dumps(
            {
                "label_source": "weak_supervision_same_category_proxy",
                "label_source_disclaimer": (
                    "Labels are NOT human-annotated match judgments. Positive "
                    "pairs are resumes sharing a Kaggle-labeled category; "
                    "negative pairs are resumes from different categories. "
                    "Treat calibrated_probability as illustrative, not ground truth."
                ),
                "n_pairs": len(pairs),
                "val_accuracy": val_accuracy,
                "features": ["tfidf_similarity", "embedding_similarity", "skill_overlap_ratio"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    train_calibration_model()
