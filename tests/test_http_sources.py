from collections import Counter
from pathlib import Path
import runpy

import pandas as pd
import pytest

scripts = Path(__file__).parents[1] / "scripts"
select = runpy.run_path(str(scripts / "96_http_sources.py"))["select"]
audit = runpy.run_path(str(scripts / "97_candidate_audit.py"))["audit"]


def test_request_groups_ignore_order_and_never_propagate_labels_to_fields():
    rows = [("a", "a", 0, "benign", ["apple", "tea1"]),
            ("b", "b", 1, "benign", ["tea2", "apple"]),
            ("a", "a", 2, "sqli", ["red"]),
            ("b", "b", 3, "benign", ["red"]),
            ("b", "b", 4, "sqli", ["blue", "prior"]),
            ("b", "b", 5, "sqli", ["green", "white"])]
    stats = dict(a=Counter(), b=Counter())
    assert list(select(rows, {"prior"}, stats)) == [
        ("a", 0, "benign", 2), ("b", 5, "sqli", 2)]
    assert stats["a"]["mixed"] == stats["b"]["mixed"] == 1
    assert stats["b"]["duplicate"] == stats["b"]["empty_or_prior"] == 1


def test_candidate_audit_rejects_prior_shapes_and_label_conflicts():
    frame = pd.DataFrame({"Payload": ["abc", "abz", "dup", "dup", "new"],
                          "text_label": ["normal", "SQLi", "normal", "SQLi", "SQLi"],
                          "Label": [0, 2, 0, 2, 2]})
    result = audit(frame, {"abc"}, lambda k: k[:2])
    assert result["mixed_rows"] == 2
    assert result["outside_prior_templates"] == {"SQLi": 1}
    frame.loc[0, "Label"] = 2
    with pytest.raises(ValueError):
        audit(frame, set(), str)
