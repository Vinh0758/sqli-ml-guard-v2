from pathlib import Path
import runpy

import pandas as pd
import pytest

audit = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/200_audit_v43.py"))["audit"]


def test_group_overlap_and_label_ambiguity():
    d = pd.DataFrame(dict(event_id=list("abcd"), payload=["item1", "item2", "other", "other"],
                          attack_type=list("aabb"), is_blocked=["False"] * 4))
    d.loc[1, "attack_type"] = "b"
    result = audit(d, {"a": {"item0"}, "b": {"item0"}}, str.lower)
    assert result["groups"] == 2 and result["distinct"] == 3
    assert result["overlap_union"] == result["multi_label_groups"] == 1
    assert result["fresh_rows"] == 2 and result["fresh_groups"] == 1
    assert "other" not in str(result)
    d.loc[0, "event_id"] = "b"
    with pytest.raises(ValueError):
        audit(d, {}, str.lower)


def test_new_shapes_stay_together():
    partition = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                   "scripts/201_train_v43.py"))["partition"]
    rows = pd.Series(["abc", "abc1", "abc2", "a-b", "c-d", "e/f", "g+h", "i.j"])
    a, b = partition(rows, {"word"})
    assert len(a) and len(b)
    assert set(a["shape"]).isdisjoint(b["shape"])
    assert not {"abc", "abc1", "abc2"}.intersection(set(a.text) | set(b.text))
