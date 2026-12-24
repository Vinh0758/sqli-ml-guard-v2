"""Bounded, work-conserving microbatches for offline inference."""
from concurrent.futures import Future
from queue import Empty, Queue
from threading import Lock, Thread

import numpy as np


def batch_features(rows, margin, svm):
    """Deduplicate identical strings within this call and pool each request separately."""
    if not rows or any(not row for row in rows):
        raise ValueError("Expected nonempty requests")
    index = {}
    inverse = [index.setdefault(t, len(index)) for row in rows for t in row]
    texts = list(index)
    scores = np.column_stack([margin(i, texts) for i in range(5)] + [svm.decision_function(texts)])
    if scores.shape != (len(texts), 6) or not np.isfinite(scores).all():
        raise ValueError("Invalid base scores")
    starts = np.cumsum([0]+[len(row) for row in rows[:-1]])
    return np.maximum.reduceat(scores[inverse], starts, axis=0)


class BatchWorker:
    """One model owner. Each caller blocks for its own result. No batching timer."""

    def __init__(self, predict, limit=16, capacity=64):
        if not isinstance(limit, int) or not isinstance(capacity, int) or not 1 <= limit <= capacity:
            raise ValueError("Invalid queue limits")
        self._queue = Queue(capacity)
        self._lock = Lock()
        self._closed = False
        self._predict = predict
        self._limit = limit
        self._thread = Thread(target=self._run, daemon=True)
        self._thread.start()

    def score(self, fields):
        if not fields or isinstance(fields, (str, bytes)) or not all(isinstance(t, str) for t in fields):
            raise ValueError("Expected a list of field values")
        future = Future()
        with self._lock:
            if self._closed:
                raise RuntimeError("Worker closed")
            self._queue.put_nowait((tuple(fields), future))
        return future.result()

    def _run(self):
        while True:
            first = self._queue.get()
            if first is None:
                return
            items = [first]
            stop = False
            while len(items) < self._limit:
                try:
                    item = self._queue.get_nowait()
                except Empty:
                    break
                if item is None:
                    stop = True
                    break
                items.append(item)
            try:
                result = list(self._predict([fields for fields, _ in items]))
                if len(result) != len(items):
                    raise ValueError("Wrong result count")
            except Exception as exc:
                for _, future in items:
                    future.set_exception(exc)
            else:
                for (_, future), value in zip(items, result):
                    future.set_result(value)
            if stop:
                return

    def close(self):
        with self._lock:
            if not self._closed:
                self._closed = True
                self._queue.put(None)
        self._thread.join()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
