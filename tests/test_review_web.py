from pathlib import Path
import runpy
import pytest
from fastapi import HTTPException

mod = runpy.run_path(str(Path(__file__).parents[1] / "web/review.py"))


def test_blind_save_resume_export(tmp_path):
    path = tmp_path / "manual.csv"
    path.write_text("id,decision,note\na,,\nb,,\n")
    items = {key: dict(text="private", lr=1, svm=0, why="hint"+key) for key in "ab"}

    def endpoints():
        return {r.name: r.endpoint for r in mod["create_app"](items, path).routes}

    api = endpoints()
    assert all("why" not in r and "lr" not in r for r in api["get_rows"]())
    decision = mod["Decision"](decision="unsure", note="Cần xem thêm")
    api["save"]("a", decision)
    rows = endpoints()["get_rows"]()
    assert rows[0]["note"] == decision.note and rows[0]["lr"] == 1
    assert "svm" not in rows[1]
    with pytest.raises(HTTPException) as err:
        api["save"]("a", decision)
    assert err.value.status_code == 409
    csv = api["export"]().body.decode("utf-8-sig")
    assert "hinta" in csv and "hintb" not in csv and "private" not in csv


def test_prevent_bad_manual_labels():
    with pytest.raises(ValueError):
        mod["Decision"](decision="unknown")
