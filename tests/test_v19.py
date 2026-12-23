from pathlib import Path
import runpy

import numpy as np
import pandas as pd

survey = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/139_evaluate_v19.py"))
rules = survey["rules"]


def test_explicit_labels_only():
    d = pd.DataFrame(dict(raw_request=["x"]*5, label=["normal"]+["ANOMALOUS"]*4,
                          attack_type=[None, "SQL", "NoSQL", "SQLi", "SQL_Injection"]))
    assert survey["eligible"](d).label.tolist() == [0, 1, 1]


def test_field_pairing_and_queue_preservation():
    d = dict(original=np.array([1, -1, -1, -1, 1]), adjusted=np.array([-.2, -1, -1, -1, .1]),
             starts=np.array([0, 1, 3, 4]), word=np.array([-2, 1, -2, 1, 1]),
             char=np.array([-2, -2, 1, 1, 1]))
    high, review = rules["predict"](d, dict(weight=.5, penalty=0., cutoff=0.))
    assert high.tolist() == [False, False, False, True]
    assert review.tolist() == [True, False, True, False]


def test_no_extra_dev_false_positive_on_ties():
    y = np.arange(495) < 151
    a = np.full(495, -1.)
    a[:87] = a[151:164] = 1.
    d = dict(y=y, original=a, adjusted=a, starts=np.arange(495), word=a, char=a)
    selected, trials = rules["choose"](d)
    assert len(trials) == 168
    high, review = rules["predict"](d, selected)
    assert high.sum() == 100 and not review.any()
