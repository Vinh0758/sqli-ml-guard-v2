"""Short-circuit the V26 supplemental queue, preserving primary alerts."""
import numpy as np
from .disagreement import probability

COLUMNS = ["v13", "v18_char", "v18_word", "v22", "v23"]


def route(get_margin, model, cutoff, *, lazy=True):
    """Return 0 for no alert, 1 for V13, 2 for additional manual review."""
    if len(model["weights"]) != len(COLUMNS) or not 0 <= cutoff <= 1:
        raise ValueError("Invalid review configuration")
    x = np.zeros((1, len(COLUMNS)))

    def read(i):
        x[0, i] = get_margin(i)
        if not np.isfinite(x[0, i]):
            raise ValueError("Invalid model score")

    read(0)
    if lazy and x[0, 0] >= 0:
        return 1
    for i in range(1, 4):
        read(i)
    defer = lazy and model["weights"][4] == 0
    if not defer:
        read(4)
    if x[0, 0] >= 0:
        return 1
    if probability(x, model)[0] < cutoff:
        return 0
    if defer:
        if np.any(x[0, 1:4] >= 0):
            return 2
        read(4)
    return 2 if np.any(x[0, 1:] >= 0) else 0
