from pathlib import Path
import runpy
import sqlite3

import pandas as pd
import pytest

module = runpy.run_path(str(Path(__file__).parents[1] / "scripts/102_zenodo_inventory.py"))


def test_holdout_and_conflicting_labels_never_enter_training():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE prior(k BLOB, template BLOB)")
    digest = module["prior"]["digest"]
    db.execute("INSERT INTO prior VALUES (?,?)", (digest("old"), digest("_")))
    data = pd.DataFrame([
        ("old", 0, "train"), ("similar", 0, "train"),
        ("one.", 1, "train"), ("two.", 1, "test"),
        ("three..", 0, "train"), ("four..", 1, "train"),
        ("five...", 0, "train"), ("five...", 0, "val"),
        ("six....", 1, "train"), ("six....", 0, "test"),
        ("seven.....", 1, "train"),
    ], columns=["text", "label", "part"]).assign(archive="fixture")
    result, stats = module["screen"](data, db)
    assert result.loc[result.train_candidate, "text"].tolist() == ["seven....."]
    assert result.loc[result.text.eq("five..."), "part"].tolist() == ["val"]
    assert stats["mixed"] == 2
    assert stats["prior_rows"] == 1
    assert "similar" not in set(result.text)
    with pytest.raises(ValueError):
        module["screen"](data.assign(label=9), db)
    db.close()
