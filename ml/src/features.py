"""Feature engineering: TF-IDF + sentence embeddings + structured features.

Three feature families are concatenated into one dense matrix per
document:
  1. TF-IDF (word + bigram) over the cleaned text -- captures
     domain-specific vocabulary (e.g. "kubernetes", "gaap") that a
     general-purpose embedding model may under-weight.
  2. Sentence-transformer embeddings -- capture semantic similarity even
     when exact terms differ (e.g. "led a team" vs "managed engineers").
  3. Structured counts (num_skills, years_experience, has_degree) derived
     from `text_parsing.py` -- cheap, interpretable signals that pure
     text vectorizers can't reliably extract on their own.

The TfidfVectorizer is fit ONLY on the training partition (see
preprocessing.py's leakage note) and reused via `.transform()` for
val/test and, later, for live inference in the API.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

from .config import EMBEDDING_MODEL_NAME, TFIDF_MAX_FEATURES, TFIDF_MIN_DF, TFIDF_NGRAM_RANGE
from .text_parsing import parse_document

_embedding_model: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def build_tfidf_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(
        max_features=TFIDF_MAX_FEATURES,
        ngram_range=TFIDF_NGRAM_RANGE,
        min_df=TFIDF_MIN_DF,
        stop_words="english",
        sublinear_tf=True,
    )


def structured_features(texts: pd.Series) -> np.ndarray:
    """num_skills, years_experience (0 if unknown), has_degree, num_responsibilities."""
    rows = []
    for text in texts:
        doc = parse_document(text)
        rows.append(
            [
                len(doc.skills),
                doc.years_experience or 0,
                1 if doc.education_levels else 0,
                len(doc.responsibilities),
            ]
        )
    return np.array(rows, dtype=np.float32)


def embed_texts(texts: pd.Series, batch_size: int = 32) -> np.ndarray:
    model = get_embedding_model()
    return model.encode(
        texts.tolist(),
        batch_size=batch_size,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )


def fit_transform_train(
    train_df: pd.DataFrame,
) -> tuple[sparse.csr_matrix, TfidfVectorizer, np.ndarray]:
    vectorizer = build_tfidf_vectorizer()
    tfidf = vectorizer.fit_transform(train_df["clean_text"])
    embeddings = embed_texts(train_df["text"])
    structured = structured_features(train_df["text"])
    features = sparse.hstack(
        [tfidf, sparse.csr_matrix(embeddings), sparse.csr_matrix(structured)]
    ).tocsr()
    return features, vectorizer, structured


def transform(df: pd.DataFrame, vectorizer: TfidfVectorizer) -> sparse.csr_matrix:
    tfidf = vectorizer.transform(df["clean_text"])
    embeddings = embed_texts(df["text"])
    structured = structured_features(df["text"])
    return sparse.hstack(
        [tfidf, sparse.csr_matrix(embeddings), sparse.csr_matrix(structured)]
    ).tocsr()


FEATURE_BLOCK_NAMES = ["tfidf", "embedding", "structured"]
STRUCTURED_FEATURE_NAMES = ["num_skills", "years_experience", "has_degree", "num_responsibilities"]
