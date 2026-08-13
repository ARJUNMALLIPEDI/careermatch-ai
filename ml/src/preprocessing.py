"""Load the raw dataset, clean it, and produce a leakage-safe split.

Design notes:
  - We split BEFORE any vectorizer/embedding model is fit. `features.py`
    fits TF-IDF and reads embeddings only on the train partition; val/test
    are transformed with the already-fit vectorizer. Fitting on the full
    dataset first (then splitting) is the single most common source of
    silent data leakage in text-classification tutorials, and we
    explicitly avoid it here.
  - Split is stratified on `Category` so rare classes still appear in
    val/test rather than only in train.
  - Duplicate resumes (exact text duplicates exist in the raw Kaggle
    dataset) are dropped before splitting -- otherwise the same resume
    could appear in both train and test, inflating test accuracy.
"""
from __future__ import annotations

import pandas as pd
from sklearn.model_selection import train_test_split

from .config import (
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    RAW_RESUME_CSV,
    TEST_SIZE,
    VAL_SIZE,
)
from .text_parsing import normalize_text

MIN_TEXT_LENGTH = 50  # drop near-empty rows (parsing artifacts / corrupt rows)


def load_raw() -> pd.DataFrame:
    if not RAW_RESUME_CSV.exists():
        raise FileNotFoundError(
            f"{RAW_RESUME_CSV} not found. Run `make data` first "
            "(see README.md 'Dataset setup')."
        )
    df = pd.read_csv(RAW_RESUME_CSV)

    # The Kaggle export has used both `Resume` and `Resume_str` as the
    # text column name across dataset versions; normalize defensively.
    text_col = "Resume" if "Resume" in df.columns else "Resume_str"
    df = df.rename(columns={text_col: "text", "Category": "category"})[["category", "text"]]
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(subset=["text", "category"]).copy()
    df["text"] = df["text"].astype(str).str.strip()
    df["category"] = df["category"].astype(str).str.strip()
    df = df[df["text"].str.len() >= MIN_TEXT_LENGTH]

    before = len(df)
    df = df.drop_duplicates(subset=["text"])
    dropped = before - len(df)
    if dropped:
        print(f"Dropped {dropped} exact-duplicate resumes before splitting.")

    df["clean_text"] = df["text"].map(normalize_text)

    # Categories with fewer than 2 examples can't be stratified; report
    # and drop rather than silently crash sklearn's stratify option.
    counts = df["category"].value_counts()
    too_rare = counts[counts < 2].index.tolist()
    if too_rare:
        print(f"Dropping categories with <2 examples (can't stratify): {too_rare}")
        df = df[~df["category"].isin(too_rare)]

    return df.reset_index(drop=True)


def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    train_df, temp_df = train_test_split(
        df,
        test_size=(VAL_SIZE + TEST_SIZE),
        stratify=df["category"],
        random_state=RANDOM_SEED,
    )
    relative_test_size = TEST_SIZE / (VAL_SIZE + TEST_SIZE)
    val_df, test_df = train_test_split(
        temp_df,
        test_size=relative_test_size,
        stratify=temp_df["category"],
        random_state=RANDOM_SEED,
    )
    return (
        train_df.reset_index(drop=True),
        val_df.reset_index(drop=True),
        test_df.reset_index(drop=True),
    )


def run() -> None:
    df = clean(load_raw())
    train_df, val_df, test_df = split(df)

    print(
        f"Rows -- total: {len(df)}, train: {len(train_df)}, "
        f"val: {len(val_df)}, test: {len(test_df)}, "
        f"categories: {df['category'].nunique()}"
    )

    train_df.to_csv(PROCESSED_DATA_DIR / "train.csv", index=False)
    val_df.to_csv(PROCESSED_DATA_DIR / "val.csv", index=False)
    test_df.to_csv(PROCESSED_DATA_DIR / "test.csv", index=False)
    print(f"Wrote train/val/test CSVs to {PROCESSED_DATA_DIR}")


if __name__ == "__main__":
    run()
