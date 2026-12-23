from pathlib import Path
import runpy

import pandas as pd

survey = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/124_shopping_survey.py"))


def test_unique_query_and_prior_exclusion():
    seen = {survey["group_key"]("chair")}
    series = pd.Series(["chair", "lamp", "lamp", None, "", " "])
    n, values = survey["clean"](series, seen.__contains__)
    assert n == 2
    assert list(values.values()) == ["lamp"]
    seen.update(values)
    assert survey["clean"](series, seen.__contains__) == (2, {})


def test_scope_limit():
    series = pd.Series(["a" * (survey["MAX_CHARS"] + 1)])
    assert survey["clean"](series, lambda k: False) == (0, {})
