"""Loads the trained job-category model and serves predictions.

Artifacts (`model.joblib`, `tfidf_vectorizer.joblib`, `label_encoder.joblib`,
`model_metadata.json`) are produced by `ml/src/train.py` (`make train`)
and loaded here read-only -- the API never retrains, per the "save
artifacts so the API can perform inference without retraining"
requirement. Loaded once per process (module-level singleton) since the
embedding model alone is too expensive to reload per request.
"""
from __future__ import annotations

import json
import logging
import threading

import joblib
import numpy as np
import pandas as pd
from app.core.config import get_settings
from app.core.exceptions import ModelNotAvailableError

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_state: dict = {"loaded": False}


def _artifact_paths():
    artifacts_dir = get_settings().ml_artifacts_dir
    return {
        "model": artifacts_dir / "model.joblib",
        "vectorizer": artifacts_dir / "tfidf_vectorizer.joblib",
        "label_encoder": artifacts_dir / "label_encoder.joblib",
        "metadata": artifacts_dir / "model_metadata.json",
    }


def _ensure_loaded() -> None:
    if _state["loaded"]:
        return
    with _lock:
        if _state["loaded"]:  # re-check after acquiring the lock
            return
        paths = _artifact_paths()
        missing = [name for name, p in paths.items() if not p.exists()]
        if missing:
            raise ModelNotAvailableError(
                "Category prediction model is not available. Run `make train` to "
                "generate ml/artifacts/*.joblib before using this endpoint.",
                details={"missing_artifacts": missing},
            )

        logger.info(
            "loading_ml_artifacts",
            extra={"artifacts_dir": str(get_settings().ml_artifacts_dir)},
        )
        _state["model"] = joblib.load(paths["model"])
        _state["vectorizer"] = joblib.load(paths["vectorizer"])
        _state["label_encoder"] = joblib.load(paths["label_encoder"])
        _state["metadata"] = json.loads(paths["metadata"].read_text())
        _state["loaded"] = True


def is_model_available() -> bool:
    paths = _artifact_paths()
    return all(p.exists() for p in paths.values())


def get_vectorizer():
    """Shared TF-IDF vectorizer, reused by match_service so category
    prediction and compatibility scoring stay consistent instead of each
    fitting/loading their own copy."""
    _ensure_loaded()
    return _state["vectorizer"]


def predict_category(text: str, top_k: int = 3) -> dict:
    """Returns predicted_category, confidence, model_name, and a top-k breakdown.

    Rebuilds the exact same feature representation used at training time
    (ml.src.features.transform) so inference and training never drift
    apart -- there is exactly one feature-engineering code path.
    """
    _ensure_loaded()

    # Imported lazily: these pull in sentence-transformers/sklearn, which
    # are only needed once we actually know artifacts exist.
    from ml.src.features import transform
    from ml.src.text_parsing import normalize_text

    model = _state["model"]
    vectorizer = _state["vectorizer"]
    label_encoder = _state["label_encoder"]
    metadata = _state["metadata"]

    df = pd.DataFrame({"text": [text], "clean_text": [normalize_text(text)]})
    X = transform(df, vectorizer)

    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(X)[0]
    else:
        # Fallback for any model without predict_proba: one-hot the prediction.
        pred_idx = model.predict(X)[0]
        probabilities = np.zeros(len(label_encoder.classes_))
        probabilities[pred_idx] = 1.0

    top_k = min(top_k, len(probabilities))
    top_indices = np.argsort(probabilities)[::-1][:top_k]

    predicted_idx = int(top_indices[0])
    return {
        "predicted_category": label_encoder.classes_[predicted_idx],
        "confidence": float(probabilities[predicted_idx]),
        "model_name": metadata.get("selected_model", "unknown"),
        "top_k": [
            {"category": label_encoder.classes_[i], "probability": float(probabilities[i])}
            for i in top_indices
        ],
    }
