import base64
import runpy
import sys
from pathlib import Path

import pandas as pd

scripts = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(scripts))
try:
    study = runpy.run_path(str(scripts / "204_normal_v46.py"))
finally:
    sys.path.pop(0)


def test_pick_excludes_conflicts_positives_and_seen_groups():
    frame = pd.DataFrame(dict(Sentence=["seen", "X1", "x2", "bad", "ok", "OK"],
                              Label=[0, 0, 1, 1, 0, 0]))
    assert study["pick"](frame, {"seen"}, 10).Sentence.tolist() == ["ok"]


def test_validation_is_single_value_without_body(monkeypatch):
    def row(target, body="", source="synthetic"):
        data = f"GET /?{target} HTTP/1.1\r\n\r\n{body}".encode()
        return dict(raw_bytes_b64=base64.b64encode(data), source=source,
                    family="benign", label=0)
    frame = pd.DataFrame([row("q=a+b"), row("a=x&b=y"), row("q=z", "body"),
                          row("q=skip", source="ai-waf-dataset")])
    monkeypatch.setattr(pd, "read_parquet", lambda path: frame)
    assert study["queries"](None, True).Sentence.tolist() == ["a b"]
    assert study["queries"](None, False).Sentence.tolist() == ["a b", "x", "y"]
