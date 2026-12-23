import numpy as np
import pytest

from sqliguard.context_calibration import apply, fit_offsets
from sqliguard.field_context import tagged, json_fields, with_context
from sqliguard.middleware import json_values


def test_context_is_scoped_and_preserves_json_order():
    body = '{"account":{"user_id":"blue"},"q":["red","green"],"number":2}'
    original = list(json_values(body))
    assert type(tagged("q", "hello")) is str
    with with_context():
        fields = list(json_fields(body))
        assert fields == original
        assert [x.role for x in fields] == ["search", "search", "identifier"]
        assert all(x.location == "json" for x in fields)
        assert tagged("unknown", "blue").role == "other"
        assert tagged("Q", "test").location == "query"
    assert all(type(x) is str for x in json_fields(body))


def test_require_distinct_groups_and_both_labels():
    roles = np.repeat("search", 6)
    y = np.array([0, 0, 0, 1, 1, 1])
    m = np.full(6, 3.)
    assert fit_offsets(m, roles, y, np.zeros(6), 1.) == {}
    assert fit_offsets(m, roles, np.ones(6), np.arange(6), 1.) == {}
    offsets = fit_offsets(m, roles, y, np.arange(6), 1.)
    assert -1 <= offsets["search"] < 0


def test_unknown_fields_retain_v13_and_max_after_shift():
    m = np.array([.05, .02, .02, .02])
    roles = np.array(["search", "other", "search", "link"])
    starts = np.array([0, 2, 3])
    assert apply(m, roles, starts, {"search": -.1}).tolist() == [True, False, True]
    with pytest.raises(ValueError):
        apply(m, roles, starts, {"other": -.1})
    with pytest.raises(ValueError):
        apply(m, roles, starts, {"search": 2.})
