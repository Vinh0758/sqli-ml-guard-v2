from concurrent.futures import ThreadPoolExecutor
from threading import Event
from queue import Full

import numpy as np
import pytest

from sqliguard.batch39 import BatchWorker, batch_features


def test_same_text_scored_once_and_pooled_per_request():
    class Svm:
        def decision_function(self, texts):
            return -np.array(list(map(len, texts)))

    def margin(i, texts):
        assert texts == ["a", "ccc", "bb"]
        return np.array(list(map(len, texts)))+i

    rows = [["a", "ccc"], ["bb"], ["a", "a"]]
    result = batch_features(rows, margin, Svm())
    np.testing.assert_array_equal(result, [[3, 4, 5, 6, 7, -1], [2, 3, 4, 5, 6, -2],
                                           [1, 2, 3, 4, 5, -1]])
    with pytest.raises(ValueError):
        batch_features([[]], margin, Svm())


def test_concurrent_callers_and_close():
    values = [[str(i)] for i in range(100)]
    with BatchWorker(lambda rows: [r[0] for r in rows], limit=4) as worker:
        with ThreadPoolExecutor(8) as pool:
            assert list(pool.map(worker.score, values)) == [r[0] for r in values]
        with pytest.raises(ValueError):
            worker.score("not a list")
    worker.close()
    with pytest.raises(RuntimeError):
        worker.score(["late"])


def test_recover_from_prediction_failure():
    def predict(rows):
        if rows[0][0] == "fail":
            raise ValueError("invalid")
        return rows

    with BatchWorker(predict) as worker:
        with pytest.raises(ValueError, match="invalid"):
            worker.score(["fail"])
        assert worker.score(["ok"]) == ("ok",)
    with BatchWorker(lambda rows: []) as worker:
        with pytest.raises(ValueError, match="count"):
            worker.score(["a"])


def test_full_queue_does_not_drop_pending_requests():
    ready, resume = Event(), Event()

    def predict(rows):
        ready.set()
        assert resume.wait(5)
        return rows

    with BatchWorker(predict, limit=1, capacity=1) as worker, ThreadPoolExecutor(2) as pool:
        first = pool.submit(worker.score, ["first"])
        assert ready.wait(5)
        second = pool.submit(worker.score, ["second"])
        try:
            with worker._queue.not_empty:
                assert worker._queue.not_empty.wait_for(lambda: worker._queue._qsize() == 1, timeout=3)
            with pytest.raises(Full):
                worker.score(["third"])
        finally:
            resume.set()
        assert first.result() == ("first",)
        assert second.result() == ("second",)
