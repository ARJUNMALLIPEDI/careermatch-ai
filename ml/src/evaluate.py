"""Evaluation helpers shared by train.py and standalone re-evaluation.

Kept separate from train.py so a saved model can be re-scored against a
(possibly refreshed) test set without re-running the whole training
pipeline: `python -m ml.src.evaluate` loads artifacts/model.joblib and
artifacts/test.csv and regenerates the metrics report from scratch.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: no display available in CI/containers
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from .config import METRICS_DIR


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, labels: list[str]) -> dict:
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_macro": precision_score(y_true, y_pred, average="macro", zero_division=0),
        "recall_macro": recall_score(y_true, y_pred, average="macro", zero_division=0),
        "f1_macro": f1_score(y_true, y_pred, average="macro", zero_division=0),
        "precision_weighted": precision_score(y_true, y_pred, average="weighted", zero_division=0),
        "recall_weighted": recall_score(y_true, y_pred, average="weighted", zero_division=0),
        "f1_weighted": f1_score(y_true, y_pred, average="weighted", zero_division=0),
        "per_class_report": classification_report(
            y_true, y_pred, labels=labels, output_dict=True, zero_division=0
        ),
    }


def save_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: list[int],
    display_labels: list[str],
    out_path: Path,
) -> None:
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(max(8, len(labels) * 0.45), max(6, len(labels) * 0.4)))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=display_labels)
    disp.plot(ax=ax, xticks_rotation=90, cmap="Blues", colorbar=False)
    ax.set_title("Confusion Matrix")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def save_metrics_report(model_name: str, metrics: dict, out_path: Path) -> None:
    serializable = json.loads(json.dumps(metrics, default=float))
    payload = {"model": model_name, **serializable}
    out_path.write_text(json.dumps(payload, indent=2))


def print_summary(model_name: str, metrics: dict) -> None:
    print(
        f"[{model_name}] accuracy={metrics['accuracy']:.4f} "
        f"f1_macro={metrics['f1_macro']:.4f} "
        f"precision_macro={metrics['precision_macro']:.4f} "
        f"recall_macro={metrics['recall_macro']:.4f}"
    )


if __name__ == "__main__":
    import joblib
    import pandas as pd

    from .config import ARTIFACTS_DIR, PROCESSED_DATA_DIR
    from .features import transform

    model = joblib.load(ARTIFACTS_DIR / "model.joblib")
    vectorizer = joblib.load(ARTIFACTS_DIR / "tfidf_vectorizer.joblib")
    label_encoder = joblib.load(ARTIFACTS_DIR / "label_encoder.joblib")

    test_df = pd.read_csv(PROCESSED_DATA_DIR / "test.csv")
    X_test = transform(test_df, vectorizer)
    y_test = label_encoder.transform(test_df["category"])
    y_pred = model.predict(X_test)

    labels = list(range(len(label_encoder.classes_)))
    metrics = compute_metrics(y_test, y_pred, labels)
    print_summary("reloaded_model", metrics)
    save_metrics_report("reloaded_model", metrics, METRICS_DIR / "test_metrics_rerun.json")
    save_confusion_matrix(
        y_test,
        y_pred,
        labels,
        list(label_encoder.classes_),
        METRICS_DIR / "confusion_matrix_rerun.png",
    )
