import runpy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sqliguard.evaluation import grouped

ROOT = Path(__file__).resolve().parents[1]
split = runpy.run_path(str(ROOT/"scripts/72_split_v2.py"))
queue = runpy.run_path(str(ROOT/"scripts/75_review_v2.py"))["review_queue"]


def test_structure_and_hash_are_stable():
    shape = split["shape"]
    assert shape("select a from books") == shape("select b from products")
    assert shape("select a from books") != shape("select a from books where x=0")
    assert 0 <= split["bucket"]("x") < 100


def test_paired_f1_improvement():
    result = grouped([0,1,0,1], {"cnn":[0,0,0,1], "new_cnn":[0,1,0,1]}, ["x"]*4)
    assert result["paired_changes"]["cnn"]["value"] == pytest.approx(1/3)
    assert np.allclose(result["paired_changes"]["cnn"]["ci95"], [1/3,1/3])


def test_blind_queue_retains_notes(tmp_path):
    df = pd.DataFrame({"Sentence":[f"demo {i}" for i in range(11)],"Label":0})
    path = tmp_path/"blind.jsonl"
    queue(df,path)
    data = path.read_text("utf8").replace('"note":""','"note":"saved"')
    assert len(data.splitlines()) == 2 and "Label" not in data
    path.write_text(data,"utf8")
    queue(df,path)
    assert path.read_text("utf8") == data
    with pytest.raises(ValueError):
        queue(df.assign(Sentence="other"+df.Sentence),path)
