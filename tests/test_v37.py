import numpy as np
import pytest

from sqliguard.metrics37 import metrics, macro


def test_binary_confusion():
    row = metrics([1, 1, 1, 0, 0], [1, 1, 0, 1, 0])
    assert row == dict(tp=2, fn=1, tn=1, fp=1, precision=2/3, recall=2/3, f1=2/3, fpr=.5)


def test_equal_source_weights_and_missing_classes():
    perfect = metrics([1, 0]*100, [1, 0]*100)
    wrong = metrics([1, 0], [0, 1])
    pos = metrics([1], [1])
    neg = metrics([0], [1])
    assert pos["precision"] is pos["f1"] is pos["fpr"] is None
    assert neg["recall"] is None
    assert macro([perfect, wrong, pos, neg]) == dict(precision=.5, recall=.5, f1=.5, fpr=.5)
    assert metrics([1, 0], [0, 0])["precision"] is None
    with pytest.raises(ValueError):
        macro([pos, neg])


@pytest.mark.parametrize("pred", [[2], [np.nan], [], [[0]]])
def test_requires_binary_decisions(pred):
    with pytest.raises(ValueError):
        metrics([1], pred)
