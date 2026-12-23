"""Offline V26: monotone logistic stacking and consensus-aware decisions."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def fit(x, y, penalty):
    if (x.ndim != 2 or not np.isfinite(x).all() or len(x) != len(y)
            or set(np.unique(y)) != {0, 1} or penalty <= 0):
        raise ValueError("Invalid training matrix")
    mean = x.mean(axis=0)
    scale = np.maximum(x.std(axis=0), 1e-8)
    z = (x-mean)/scale

    def objective(params):
        w = params[1:]
        logits = params[0] + z @ w
        residual = expit(logits)-y
        loss = np.logaddexp(0., (1.-2.*y)*logits).sum() + penalty*(w @ w)/2
        return loss, np.r_[residual.sum(), z.T @ residual + penalty*w]

    result = minimize(objective, np.zeros(1+x.shape[1]), method="L-BFGS-B", jac=True,
                      bounds=[(None, None)]+[(0., None)]*x.shape[1])
    if not result.success:
        raise ValueError(result.message)
    w = result.x[1:]/scale
    return dict(intercept=float(result.x[0]-mean@w), weights=w.tolist())


def probability(x, model):
    if not np.isfinite(x).all():
        raise ValueError("Non-finite margins")
    return expit(x @ np.asarray(model["weights"]) + model["intercept"])


def conflict(x):
    votes = x >= 0
    return votes.any(1) & ~votes.all(1)


def decide(x, p, cutoff):
    return np.where(conflict(x), p >= cutoff, x[:, 0] >= 0)


def choose_cutoff(x, y, p, budget=13):
    # Highest cutoff retaining maximum recall under the development FP cap.
    disputed = conflict(x)
    fixed = (~disputed & (x[:, 0] >= 0) & (y == 0)).sum()
    allowed = budget-int(fixed)
    if allowed < 0:
        raise ValueError("Consensus already exceeds budget")
    neg = np.sort(p[disputed & (y == 0)])
    bound = neg[-1-allowed] if len(neg) > allowed else -1.
    eligible = p[disputed & (y == 1) & (p > bound)]
    return float(eligible.min()) if len(eligible) else float(np.nextafter(1., np.inf))


def calibration(y, p):
    if not len(y) or len(y) != len(p) or not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Expected aligned probabilities")
    bins = []
    error = 0.
    idx = np.minimum((10*p).astype(int), 9)
    for i in np.unique(idx):
        m = idx == i
        error += abs(float((p[m]-y[m]).sum()))
        bins.append(dict(bin=int(i), n=int(m.sum()), positives=int(y[m].sum()), mean=float(p[m].mean())))
    return dict(brier=float(np.mean((p-y)**2)), ece=error/len(y), bins=bins)
