import pandas as pd
import pytest

from sqliguard.dataio import group_key
from sqliguard.split import split_kaggle


def test_split_preserves_rows_and_groups():
    df = pd.DataFrame([(f"item {letter} {n}", i % 2)
                       for i, letter in enumerate("abcdefghijklmnopqrst")
                       for n in (1, 22)], columns=["Sentence", "Label"])
    parts, report = split_kaggle(df)
    assert report["overlap_groups"] == 0
    train, val = parts["train"], parts["val"]
    assert set(train.Sentence.map(group_key)).isdisjoint(val.Sentence.map(group_key))
    pd.testing.assert_frame_equal(pd.concat(parts.values()).sort_index(), df)
    pd.testing.assert_frame_equal(val, split_kaggle(df)[0]["val"])


def test_reject_normalized_duplicates():
    df = pd.DataFrame({"Sentence": ["Text", "text"], "Label": [0, 1]})
    with pytest.raises(ValueError, match="trùng"):
        split_kaggle(df)
