import pandas as pd
import pytest

from sqliguard.audit import audit_kaggle


def frame(*rows):
    return pd.DataFrame(rows, columns=["Sentence", "Label"])


def test_conflict_counted_once_and_groups_mask_numbers():
    clean = frame(("item 1", 0), ("item 22", 0))
    raw = frame(("item 1", 0), ("item 22", 0), ("S", 1), ("s", 0), ("s", 0))
    summary, review = audit_kaggle(raw, clean, frame(), frame(("S", 1)))
    assert summary["clean_groups"] == 1
    assert summary["clean_conflicts"] == 0
    assert summary["raw_conflicts"] == 1
    assert review[["raw_0", "raw_1"]].values.tolist() == [[2, 1]]


def test_conflict_in_clean_is_visible():
    raw = frame(("abc", 0), ("ABC", 1))
    summary, review = audit_kaggle(raw, raw.head(1), frame(), frame())
    assert summary["clean_conflicts"] == 1
    assert review.status.tolist() == ["keep"]


@pytest.mark.parametrize("other", [frame(), frame(("a", 0)), frame(("b", 1))])
def test_missing_duplicate_or_changed_label(other):
    with pytest.raises(ValueError):
        audit_kaggle(frame(("a", 0), ("b", 0)), frame(("a", 0)), frame(), other)
