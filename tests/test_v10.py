from pathlib import Path
import runpy

import numpy as np
import pytest

from sqliguard.http_priority import choose, queues, score

scripts = Path(__file__).parents[1] / "scripts"
paired = runpy.run_path(str(scripts / "115_evaluate_v10.py"))["paired"]


def test_caps_and_queue_order_with_ties():
    p = np.full((3, 5), .8)
    n = np.full((3, 100), .1)
    n[:, :10] = .6
    rule, _ = choose((p, p[0]), (n, n[0], np.arange(100)))
    high, review = queues(n, n[0], rule)
    assert not (high & review).any()
    assert np.all(high.sum(1) <= 5)
    assert np.all((high | review).sum(1) <= 12)


def test_score_combines_fields_before_aggregation():
    cnn = np.array([[.9, .1, .9]]*3)
    lr = np.array([.1, .9, .9])
    np.testing.assert_allclose(score(cnn, lr, .5, np.array([0, 2])), [[.5, .9]]*3)
    with pytest.raises(ValueError):
        score(cnn, lr, 1.5)
    with pytest.raises(ValueError):
        score(cnn, lr, .5, np.array([1]))


def test_paired_resampling_keeps_seeds_and_duplicates_together():
    a = np.array([[True, False, False]]*3)
    result = paired(a, a, ["one", "one", "two"])
    assert result["groups"] == 2
    assert result["delta"]["ci95"] == [0, 0]
    assert result["v9"]["rate"] == pytest.approx(1/3)


def test_frozen_generator_has_distinct_keys():
    module = runpy.run_path(str(scripts / "116_prepare_f4.py"))
    rows = module["build"]()
    assert len({module["group_key"](row["text"]) for row in rows}) == len(rows) == 300
    assert {row["label"] for row in rows} == {0}


def test_holdout_only_reads_eligible_queries():
    module = runpy.run_path(str(scripts / "117_http_holdout.py"))
    query = module["query_values"]
    assert query({"method":"GET", "url":"/?q=tea&sort=asc"}) == ["tea", "asc"]
    assert not query({"method":"POST", "url":"/?q=tea"})
    assert not query({"method":"GET", "url":"/?q=tea&token=example"})
    assert not query({"method":"GET", "url":"/?q="+"a"*201})
