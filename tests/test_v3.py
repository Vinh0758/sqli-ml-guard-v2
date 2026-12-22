from pathlib import Path
import runpy

import numpy as np
import pytest

from sqliguard.routing import V2, choose, dev_mask, route

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
fields = runpy.run_path(str(SCRIPTS/"78_http_v3.py"))["fields"]
form = runpy.run_path(str(SCRIPTS/"79_forms_v3.py"))["flagged_form"]


def test_routing_boundaries_and_negative():
    labels, use = route(np.array([[.1,.9],[.2,.7],[.8,.3],[.95,.01]]),V2)
    assert labels.tolist()==[0,1,0,1]
    assert use.tolist()==[False,True,True,False]


def test_split_is_stable_within_group():
    assert dev_mask(["1234","81","1234","f0"]).tolist()==[True,False,True,False]


def test_choose_rejects_one_class():
    with pytest.raises(ValueError):
        choose([(np.zeros((2,2)),np.array([0,0]))])


def test_choose_promotes_correct_deep_prediction():
    scores = np.array([[.04,.9],[.001,.9]])
    band = choose([(scores,np.array([1,0]))])
    assert route(scores,band)[0].tolist()==[1,0]


def test_offline_extract_matches_scope():
    raw = 'POST /?q=x&q=y HTTP/1.1\nContent-Type: application/json\n\n{"a":["demo"]}'
    assert fields(raw)==["x","y","demo"]


def test_form_requires_named_field_and_no_query_conflict():
    raw = (b'--abcd-B--\nPOST / HTTP/1.1\nContent-Type: application/x-www-form-urlencoded\n'
           b'--abcd-C--\nitem=demo\n--abcd-H--\nMessage: [id "942100"] found within ARGS:item: data\n')
    assert form(raw)==["demo"]
    assert not form(raw.replace(b"POST / ",b"POST /?item=abc "))
    assert not form(raw.replace(b"item",b"password"))
