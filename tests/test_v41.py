import json
from pathlib import Path
import runpy
import pytest

audit = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/197_readiness_v41.py"))


def test_unique_groups():
    pool = [("a", "one", "boolean"), ("a", "two", "stacked"), ("b", "three", "boolean")]
    rows = audit["review"](pool.copy(), 2)
    assert rows == audit["review"](pool.copy(), 2)
    assert "three" in {r["text"] for r in rows}
    assert all(not r["family"] for r in rows)
    with pytest.raises(ValueError):
        audit["review"](pool, 3)


def test_preserve_local_annotations(tmp_path):
    path = tmp_path / "review.jsonl"
    rows = audit["review"]([("a", "one", "boolean")], 1)
    prepare = audit["prepare"]
    assert prepare(path, rows) == 0
    saved = json.dumps(dict(rows[0], family="stacked"))
    path.write_text(saved)
    assert prepare(path, rows) == 1
    with pytest.raises(ValueError):
        prepare(path, [dict(rows[0], text="changed")])
    assert path.read_text() == saved
    path.write_text(json.dumps(dict(rows[0], family="invalid")))
    with pytest.raises(ValueError):
        prepare(path, rows)
