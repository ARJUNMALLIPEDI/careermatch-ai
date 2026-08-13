"""Download the training dataset.

Dataset: "Resume Dataset" by snehaanbhawal on Kaggle
  https://www.kaggle.com/datasets/snehaanbhawal/resume-dataset
License: per Kaggle dataset page (CC0 / public domain declared by uploader
  at time of writing -- re-verify on the dataset page before redistribution).
Contents: ~2400 resumes across ~25 job categories (Category, Resume_str /
  Resume columns). This is a widely-used, real, labeled corpus for resume
  category classification (not scraped or fabricated for this project).

Why this dataset: it gives genuine ground-truth labels for the "predict
job category" requirement, at a scale (thousands of rows, ~25 balanced-ish
classes) large enough to support a real train/val/test split and to
observe actual class-imbalance behavior, without requiring any manual
labeling on our part.

This script requires Kaggle API credentials (~/.kaggle/kaggle.json) --
see README.md "Dataset setup" for how to generate one. It is a thin
wrapper so `make data` is a single reproducible command; it does not
invent or alter the data in any way.
"""
from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

from .config import RAW_DATA_DIR, RAW_RESUME_CSV

KAGGLE_DATASET = "snehaanbhawal/resume-dataset"


def download() -> Path:
    if RAW_RESUME_CSV.exists():
        print(f"Already present: {RAW_RESUME_CSV}")
        return RAW_RESUME_CSV

    try:
        import kaggle  # noqa: F401  (import triggers credential check)
    except OSError as exc:
        sys.exit(
            "Kaggle credentials not found. Create an API token at "
            "https://www.kaggle.com/settings -> 'Create New Token', save it "
            "to ~/.kaggle/kaggle.json, and chmod 600 it. "
            f"Original error: {exc}"
        )

    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()

    print(f"Downloading {KAGGLE_DATASET} ...")
    api.dataset_download_files(KAGGLE_DATASET, path=str(RAW_DATA_DIR), unzip=False)

    zip_path = RAW_DATA_DIR / "resume-dataset.zip"
    if not zip_path.exists():
        candidates = list(RAW_DATA_DIR.glob("*.zip"))
        if not candidates:
            sys.exit("Download did not produce a zip file; check Kaggle API output above.")
        zip_path = candidates[0]

    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(RAW_DATA_DIR)
    zip_path.unlink()

    # The Kaggle export sometimes nests files or uses a slightly different
    # filename across dataset versions; normalize to RAW_RESUME_CSV.
    if not RAW_RESUME_CSV.exists():
        csvs = list(RAW_DATA_DIR.rglob("*.csv"))
        if not csvs:
            sys.exit("No CSV found after extraction; inspect ml/data/raw manually.")
        shutil.move(str(csvs[0]), RAW_RESUME_CSV)

    print(f"Saved to {RAW_RESUME_CSV}")
    return RAW_RESUME_CSV


if __name__ == "__main__":
    download()
