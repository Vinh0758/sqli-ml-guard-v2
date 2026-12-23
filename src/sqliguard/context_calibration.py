"""Bounded offline adjustment for known HTTP field roles."""
import numpy as np
from scipy.optimize import brentq
from scipy.special import expit


def fit_offsets(margins, roles, labels, groups, penalty):
    """Fit on single-value requests; balance repeated templates within role."""
    if penalty <= 0 or not np.isfinite(margins).all():
        raise ValueError("Invalid regularization or scores")
    offsets = {}
    for role in sorted(set(roles) - {"other"}):
        use = roles == role
        y, m, g = labels[use], margins[use], groups[use]
        if min(len(np.unique(g[y == k])) for k in (0, 1)) < 3:
            continue
        _, idx, n = np.unique(g, return_inverse=True, return_counts=True)
        weights = 1/n[idx]

        def derivative(b):
            return float(weights @ (expit(m+b)-y)) + penalty*b

        bound = 1+len(y)/penalty
        offsets[str(role)] = float(np.clip(brentq(derivative, -bound, bound), -1., 1.))
    return offsets


def apply(margins, roles, starts, offsets):
    if len(roles) != len(margins) or not np.isfinite(margins).all():
        raise ValueError("Invalid field scores")
    if not len(starts) or starts[0] != 0 or starts[-1] >= len(roles) or np.any(np.diff(starts) <= 0):
        raise ValueError("Invalid request boundaries")
    if "other" in offsets or any(not np.isfinite(b) or abs(b) > 1 for b in offsets.values()):
        raise ValueError("Invalid role offset")
    shift = np.array([offsets.get(r, 0.) for r in roles])
    return np.maximum.reduceat(margins + shift, starts) >= 0
