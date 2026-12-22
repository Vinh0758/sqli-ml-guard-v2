from pathlib import Path
import runpy
import sqlite3

import numpy as np
import pandas as pd
import pytest

scripts = Path(__file__).parents[1] / "scripts"
train = runpy.run_path(str(scripts / "103_train_v7.py"))
http = runpy.run_path(str(scripts / "104_http_params.py"))


def test_combine_blocks_holdout_templates_and_repeated_keys():
    old = pd.DataFrame({"Sentence": ["first."]})
    rb = pd.DataFrame({"Sentence": ["second.."]})
    sql = pd.DataFrame({"Sentence": ["third..."]})
    combined, dropped = train["combine"](old, rb, sql, pd.Series(["held.."]))
    assert combined.Sentence.tolist() == ["first.", "third..."]
    assert dropped == 1
    with pytest.raises(ValueError):
        train["combine"](old, old, sql, pd.Series(["held.."]))


def test_parameter_filter_and_metrics():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE prior(k BLOB, template BLOB)")
    digest = http["prior"]["digest"]
    db.execute("INSERT INTO prior VALUES (?,?)", (digest("prior"), digest("_")))
    frame = pd.DataFrame(dict(payload=["prior", "test", "a1", "a2", "fresh", "new."],
                              attack_type=["norm", "norm", "norm", "sqli", "sqli", "norm"],
                              label=["norm", "norm", "norm", "anom", "anom", "norm"]))
    data, stats = http["filter_data"](frame, db, {"test"})
    assert stats["mixed_rows"] == 2
    assert data.payload.tolist() == ["fresh", "new."]
    assert data.novel.tolist() == [False, True]
    metrics = http["metrics"](data.y.to_numpy(), np.array([.5, .1]))
    assert metrics["f1"] == 1 and metrics["fpr"] == 0
    assert http["metrics"](np.array([1]), np.array([.4]))["fpr"] is None
    db.close()
