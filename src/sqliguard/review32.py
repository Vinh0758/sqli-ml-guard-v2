"""Two-level offline triage. Neither level implies automatic blocking."""
import numpy as np


def levels(a, b, cutoff_a, cutoff_b):
    a, b = np.asarray(a), np.asarray(b)
    if a.ndim != 1 or a.shape != b.shape:
        raise ValueError("Unaligned probability vectors")
    for x in (a, b, np.array([cutoff_a, cutoff_b])):
        if not np.isfinite(x).all() or np.any((x < 0) | (x > 1)):
            raise ValueError("Invalid probability")
    left, right = a >= cutoff_a, b >= cutoff_b
    return left.astype(np.int8) + right.astype(np.int8)


def counts(routes):
    routes = np.asarray(routes)
    if routes.ndim != 1 or not np.isin(routes, [0, 1, 2]).all():
        raise ValueError("Invalid routes")
    return dict(n=len(routes), priority=int(sum(routes == 2)),
                review=int(sum(routes == 1)), quiet=int(sum(routes == 0)))


def audit(y, routes):
    y = np.asarray(y)
    if y.shape != np.shape(routes) or not np.isin(y, [0, 1]).all():
        raise ValueError("Invalid labels")
    return {key: counts(np.asarray(routes)[y == label])
            for label, key in [(1, "sqli"), (0, "normal")]}
