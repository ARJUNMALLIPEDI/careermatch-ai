import pandas as pd
import pytest

sklearn = pytest.importorskip("sklearn")  # requires `pip install -r ml/requirements.txt`

from ml.src.preprocessing import clean, split  # noqa: E402


def _sample_df():
    # 20 per category, not 5: the split ratios (70/15/15) mean the
    # smallest resulting slice needs at least 2 members per class for
    # stratification to succeed -- 5 per category was too few and made
    # this test flaky/broken independent of whether split() itself works.
    ds_texts = [
        f"Data science resume number {i} long enough to pass the length filter" for i in range(20)
    ]
    hr_texts = [
        f"HR resume number {i} long enough to pass the length filter" for i in range(20)
    ]
    return pd.DataFrame(
        {
            "category": ["Data Science"] * 20 + ["HR"] * 20 + ["Rare"],
            "text": ds_texts + hr_texts + ["short"],
        }
    )


def test_clean_drops_short_and_null_rows():
    df = _sample_df()
    cleaned = clean(df)
    # the 11-char "short" row and any nulls should be gone
    assert "short" not in cleaned["text"].values
    assert cleaned["text"].isna().sum() == 0


def test_clean_drops_categories_below_two_examples():
    df = _sample_df()
    cleaned = clean(df)
    assert "Rare" not in cleaned["category"].values


def test_clean_deduplicates_exact_text_matches():
    df = _sample_df()
    dup = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    cleaned = clean(dup)
    assert cleaned["text"].duplicated().sum() == 0


def test_split_is_stratified_and_disjoint():
    df = clean(_sample_df())
    train_df, val_df, test_df = split(df)

    train_texts = set(train_df["text"])
    val_texts = set(val_df["text"])
    test_texts = set(test_df["text"])
    assert train_texts.isdisjoint(val_texts)
    assert train_texts.isdisjoint(test_texts)
    assert val_texts.isdisjoint(test_texts)

    total = len(train_df) + len(val_df) + len(test_df)
    assert total == len(df)
