import numpy as np
import pytest

from sqliguard.balance35 import fit, inventory, weights


def test_mixed_groups_are_counted_not_deleted():
    groups = np.array([0, 0, 0, 1, 2])
    y = np.array([0, 1, 1, 0, 1])
    assert inventory(groups, y) == dict(rows=5, groups=3, largest=3, repeated_rows=2,
                                        mixed_groups=1, mixed_rows=3)
    w = weights(groups, y, 1.)
    assert w[0] == w[3]
    assert w[1]+w[2] == pytest.approx(w[4])


@pytest.mark.parametrize("power", [0., .25, .5, .75, 1.])
def test_mass_by_class(power):
    y = np.arange(12) % 2
    groups = np.arange(12) // 5
    w = weights(groups, y, power)
    for k in (0, 1):
        assert w[y == k].sum() == pytest.approx(sum(y == k))
    if power == 0:
        np.testing.assert_array_equal(w, np.ones(12))


def test_invalid_weight_and_group_leakage():
    y = np.arange(20) % 2
    groups = np.zeros(20)
    with pytest.raises(ValueError):
        weights(groups, y, -1.)
    with pytest.raises(ValueError, match="leakage"):
        fit(np.ones((20, 6)), y, groups, [np.arange(20) % 5], .5)
