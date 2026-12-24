import numpy as np
import pytest

from sqliguard.structure33 import morphology, aggregate


def test_unicode_classes():
    result = morphology("đ1 !")
    np.testing.assert_allclose(result, [np.log1p(4), 1., .25, .25, .25, .75, .5])
    assert np.isfinite(morphology("")).all()


def test_per_request_maxima_ignore_labels_and_order():
    a = aggregate([(["123", "abc!"], 1), (["a"], 0)])
    b = aggregate([(["abc!", "123"], 0), (["a"], 1)])
    np.testing.assert_array_equal(a, b)
    assert a.shape == (2, 7)
    assert a[0, 2] == 1 and a[0, 3] == .25
    with pytest.raises(ValueError):
        aggregate([([], 1)])
