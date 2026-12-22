from pathlib import Path
import runpy

import pandas as pd

screen = runpy.run_path(str(Path(__file__).parents[1] / "scripts/98_source_inventory.py"))["screen"]


def test_conflicts_duplicates_and_prior_templates():
    data = pd.DataFrame(dict(text=["tea1", "tea2", "ice", "ice", "old", "older", "", "x"*1001],
                             family=["a", "a", "a", "b", "a", "a", "a", "a"],
                             source=["A"]*3 + ["B"]*5, split="test"))
    clean, report = screen(data, {"old"}, lambda k: k[:3])
    assert clean.text.tolist() == ["tea1", "older"]
    assert clean.known_template.tolist() == [False, True]
    assert report["A"]["conflict_rows"] == report["B"]["conflict_rows"] == 1
    assert report["B"]["prior_rows"] == 1
    assert report["B"]["invalid"] == 2
    assert report["B"]["outside_prior_templates"] == 0


def test_only_one_representative_per_unambiguous_shape():
    choose = runpy.run_path(str(Path(__file__).parents[1] / "scripts/100_rb_inventory.py"))["choose"]
    data = pd.DataFrame({"shape": ["a", "a", "b", "b", "c"],
                         "type": ["one", "one", "two", "three", "four"]}, index=[9, 5, 2, 6, 7])
    assert choose(data).index.tolist() == [9, 7]


def test_inventory_allows_single_class_and_keeps_partition():
    module = runpy.run_path(str(Path(__file__).parents[1] / "scripts/100_rb_inventory.py"))
    values = ["sample" + "."*i for i in range(50)]
    data = pd.DataFrame(dict(SQL_Query=values, key=values, Vulnerability_Status="No",
                             Injection_Type="None_Type"))
    train, other = module["inventory_split"](data, {"sample", "old."})
    assert len(train) + len(other) == 48
    assert set(train.Label) == {0}
    assert not set(train["shape"]).intersection(other["shape"])
    assert train["shape"].map(module["split"]["bucket"]).lt(40).all()
