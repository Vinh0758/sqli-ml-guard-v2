import pytest

from sqliguard.baseline import baselines, evaluate


def test_confusion_and_group_sampling():
    result = evaluate([0, 0, 1, 1, 1], [0, 1, 1, 1, 0], ["same"] * 5)
    assert [result[k] for k in ("tn", "fp", "fn", "tp")] == [1, 1, 1, 2]
    assert result["f1"]["ci95"] == pytest.approx([2/3, 2/3])
    assert result["fpr"]["value"] == 0.5


def test_models_fit_vocabulary_only_on_train():
    for _, model in baselines():
        model.fit(["alpha", "beta", "gamma", "delta"], [0, 0, 1, 1])
        model.predict(["unique"])
        assert "uni" not in model[0].vocabulary_
        assert "alp" in model[0].vocabulary_
