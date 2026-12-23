import numpy as np
import pytest

from sqliguard.review32 import audit, counts, levels


def test_routes_on_boundary_and_both_directions():
    a = [.3, .4, .2, .4]
    b = [.5, .5, .6, .6]
    routes = levels(a, b, .4, .6)
    np.testing.assert_array_equal(routes, [0, 1, 1, 2])
    np.testing.assert_array_equal(routes, levels(b, a, .6, .4))
    report = audit([0, 0, 1, 1], routes)
    assert report["sqli"] == dict(n=2, priority=1, review=1, quiet=0)
    assert report["normal"] == dict(n=2, priority=0, review=1, quiet=1)


@pytest.mark.parametrize("bad", [[np.nan], [1.01], [-.1], [.3, .4]])
def test_invalid_scores(bad):
    with pytest.raises(ValueError):
        levels([0], bad, .4, .6)


def test_no_negatives_and_bad_labels():
    assert audit([1], [1])["normal"]["n"] == 0
    with pytest.raises(ValueError):
        audit([2], [1])
    with pytest.raises(ValueError):
        counts([3])
