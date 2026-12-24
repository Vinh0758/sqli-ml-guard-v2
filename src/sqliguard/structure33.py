"""Offline field morphology, without retaining literal values."""
import re
import numpy as np


def morphology(text):
    n = len(text)
    scale = max(n, 1)
    classes = ["a" if c.isalpha() else "d" if c.isdigit() else
               "s" if c.isspace() else "p" for c in text]
    return [np.log1p(n), len(set(text))/scale, classes.count("d")/scale,
            classes.count("p")/scale, classes.count("s")/scale,
            sum(a != b for a, b in zip(classes, classes[1:]))/scale,
            max(map(len, re.findall(r"\w+", text)), default=0)/scale]


def aggregate(rows):
    if not rows or any(not fields for fields, _ in rows):
        raise ValueError("Expected nonempty requests")
    return np.array([np.max([morphology(t) for t in fields], axis=0) for fields, _ in rows])
