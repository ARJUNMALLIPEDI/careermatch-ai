"""Central configuration for the CareerMatch AI ML pipeline.

Keeping paths, constants, and the random seed in one place makes the
pipeline reproducible: every script imports from here instead of
hardcoding values, so `train.py`, `evaluate.py`, and `match_score.py`
all agree on where data/artifacts live and how splits are drawn.
"""
from pathlib import Path

# --- Paths -------------------------------------------------------------
ML_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ML_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
ARTIFACTS_DIR = ML_ROOT / "artifacts"
METRICS_DIR = ARTIFACTS_DIR / "metrics"

RAW_RESUME_CSV = RAW_DATA_DIR / "UpdatedResumeDataSet.csv"

for _dir in (RAW_DATA_DIR, PROCESSED_DATA_DIR, ARTIFACTS_DIR, METRICS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# --- Reproducibility -----------------------------------------------------
RANDOM_SEED = 42

# --- Splits ----------------------------------------------------------
# 70/15/15 train/val/test, stratified on `Category`. Test is held out
# entirely until final evaluation; val is used for model selection and
# threshold tuning so we never leak test information into decisions.
TRAIN_SIZE = 0.70
VAL_SIZE = 0.15
TEST_SIZE = 0.15

# --- Feature engineering ------------------------------------------------
TFIDF_MAX_FEATURES = 5000
TFIDF_NGRAM_RANGE = (1, 2)
TFIDF_MIN_DF = 2

# Small, CPU-friendly sentence-transformers model. Good accuracy/speed
# tradeoff for short documents (resumes/JDs are typically < 1000 tokens).
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIM = 384

# --- Class imbalance ------------------------------------------------
# The Resume Dataset has categories ranging from ~20 to ~85 examples.
# Below this count we upsample minority classes with SMOTE on the
# combined TF-IDF+embedding feature matrix (safe because that matrix is
# numeric/dense, unlike raw text).
MIN_CLASS_COUNT_FOR_SMOTE = 40

# --- Compatibility / match-score model ----------------------------------
# Weights for the rule-based fallback score (used for explainability and
# as a sanity check against the learned calibration model). Must sum to 1.
MATCH_SCORE_WEIGHTS = {
    "tfidf_cosine": 0.30,
    "embedding_cosine": 0.40,
    "skill_overlap": 0.30,
}
