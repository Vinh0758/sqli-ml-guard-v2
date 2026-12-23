import base64
from pathlib import Path
import runpy

import pandas as pd

survey = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/123_micro_validation.py"))


def test_filter(monkeypatch):
    monkeypatch.setitem(survey["dev"]["http"]["http"], "fields", lambda s: s.split())
    data = [("red blue", 0), ("blue red", 1), ("green", 0), ("green", 0), ("yellow", 1)]
    frame = pd.DataFrame([dict(source="sample", label=y, family="sqli" if y else "benign",
        raw_bytes_b64=base64.b64encode(t.encode())) for t, y in data])
    rows, counts = survey["collect"](frame, lambda k: k == "yellow")
    assert rows == [(["green"], 0)]
    assert counts["mixed_groups"] == counts["overlap_rows"] == 1
