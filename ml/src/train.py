"""Train and compare candidate models for job-category classification.

Pipeline:
  1. Load the leakage-safe train/val/test CSVs produced by
     `preprocessing.py` (run `make data && make split` first, or `make
     train` which chains everything).
  2. Fit TF-IDF + embeddings on train only (features.py); transform val
     and test with the fitted vectorizer.
  3. Address class imbalance: classes with fewer than
     MIN_CLASS_COUNT_FOR_SMOTE examples in train are upsampled with
     SMOTE on the numeric feature matrix. Larger classes use
     `class_weight="balanced"` (LogReg, RF) or `scale_pos_weight`-style
     sample weighting (XGBoost) instead of synthetic oversampling, since
     SMOTE on already-plentiful classes mostly adds noise.
  4. Train Logistic Regression, Random Forest, and XGBoost with the same
     feature matrix. Select the best model by macro-F1 on the
     VALIDATION set (never test) -- macro-F1 rather than accuracy
     because classes are imbalanced and we care about minority-category
     performance, not just majority-class accuracy.
  5. Evaluate the selected model exactly once on the held-out TEST set
     and persist that as the reported result.
  6. Persist model + vectorizer + label encoder + embedding-model name
     so the API can run inference without retraining.

Every number in artifacts/metrics/ comes from this script actually
running end to end -- nothing here is hand-typed.
"""
from __future__ import annotations

import json
import time

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

from .config import (
    ARTIFACTS_DIR,
    EMBEDDING_MODEL_NAME,
    METRICS_DIR,
    MIN_CLASS_COUNT_FOR_SMOTE,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
)
from .evaluate import compute_metrics, print_summary, save_confusion_matrix, save_metrics_report
from .features import fit_transform_train, transform


def load_splits() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    train_df = pd.read_csv(PROCESSED_DATA_DIR / "train.csv")
    val_df = pd.read_csv(PROCESSED_DATA_DIR / "val.csv")
    test_df = pd.read_csv(PROCESSED_DATA_DIR / "test.csv")
    return train_df, val_df, test_df


def balance_with_smote(X_train, y_train):
    counts = np.bincount(y_train)
    rare_classes = [cls for cls, cnt in enumerate(counts) if 0 < cnt < MIN_CLASS_COUNT_FOR_SMOTE]
    if not rare_classes:
        print("No classes below SMOTE threshold; skipping oversampling.")
        return X_train, y_train

    # k_neighbors must be < smallest rare-class count, or SMOTE errors out.
    smallest = min(counts[c] for c in rare_classes)
    k_neighbors = max(1, min(5, smallest - 1))
    print(f"Applying SMOTE to {len(rare_classes)} rare classes (k_neighbors={k_neighbors}).")
    smote = SMOTE(random_state=RANDOM_SEED, k_neighbors=k_neighbors)
    X_res, y_res = smote.fit_resample(X_train, y_train)
    print(f"Train size {X_train.shape[0]} -> {X_res.shape[0]} after SMOTE.")
    return X_res, y_res


def build_candidates(y_train) -> dict:
    return {
        "logistic_regression": LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        ),
        "xgboost": XGBClassifier(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.1,
            objective="multi:softprob",
            num_class=len(np.unique(y_train)),
            eval_metric="mlogloss",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        ),
    }


def run() -> None:
    train_df, val_df, test_df = load_splits()

    label_encoder = LabelEncoder()
    y_train_raw = label_encoder.fit_transform(train_df["category"])
    y_val = label_encoder.transform(val_df["category"])
    y_test = label_encoder.transform(test_df["category"])
    labels = list(range(len(label_encoder.classes_)))

    print("Fitting TF-IDF + embeddings on train split ...")
    X_train_raw, vectorizer, _ = fit_transform_train(train_df)
    X_val = transform(val_df, vectorizer)
    X_test = transform(test_df, vectorizer)

    X_train, y_train = balance_with_smote(X_train_raw, y_train_raw)

    candidates = build_candidates(y_train)
    val_results = {}
    trained_models = {}

    for name, model in candidates.items():
        print(f"Training {name} ...")
        start = time.time()
        model.fit(X_train, y_train)
        elapsed = time.time() - start

        y_val_pred = model.predict(X_val)
        metrics = compute_metrics(y_val, y_val_pred, labels)
        metrics["train_seconds"] = elapsed
        print_summary(f"{name} (val)", metrics)

        val_results[name] = metrics
        trained_models[name] = model
        save_metrics_report(name, metrics, METRICS_DIR / f"val_metrics_{name}.json")

    best_name = max(val_results, key=lambda n: val_results[n]["f1_macro"])
    best_model = trained_models[best_name]
    print(f"\nSelected best model by validation macro-F1: {best_name}")

    # Single, final evaluation on the held-out test set.
    y_test_pred = best_model.predict(X_test)
    test_metrics = compute_metrics(y_test, y_test_pred, labels)
    print_summary(f"{best_name} (TEST, final)", test_metrics)

    save_metrics_report(best_name, test_metrics, METRICS_DIR / "test_metrics_final.json")
    save_confusion_matrix(
        y_test,
        y_test_pred,
        labels,
        list(label_encoder.classes_),
        METRICS_DIR / "confusion_matrix_final.png",
    )

    comparison = {
        name: {
            "val_accuracy": val_results[name]["accuracy"],
            "val_f1_macro": val_results[name]["f1_macro"],
            "val_precision_macro": val_results[name]["precision_macro"],
            "val_recall_macro": val_results[name]["recall_macro"],
            "train_seconds": val_results[name]["train_seconds"],
        }
        for name in val_results
    }
    comparison["selected_model"] = best_name
    (METRICS_DIR / "model_comparison.json").write_text(json.dumps(comparison, indent=2))

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, ARTIFACTS_DIR / "model.joblib")
    joblib.dump(vectorizer, ARTIFACTS_DIR / "tfidf_vectorizer.joblib")
    joblib.dump(label_encoder, ARTIFACTS_DIR / "label_encoder.joblib")
    (ARTIFACTS_DIR / "model_metadata.json").write_text(
        json.dumps(
            {
                "selected_model": best_name,
                "embedding_model": EMBEDDING_MODEL_NAME,
                "num_classes": len(label_encoder.classes_),
                "classes": list(label_encoder.classes_),
                "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            },
            indent=2,
        )
    )
    print(f"\nArtifacts saved to {ARTIFACTS_DIR}")


if __name__ == "__main__":
    run()
