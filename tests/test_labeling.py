import pandas as pd
import pytest
from sqliguard.labeling import attack_status, attack_type, clean_labels


@pytest.mark.parametrize("raw", [
    "' or 1=1 --",
    "' --",
    "uni/**/on sel/**/ect",                      # né tránh bằng chú thích
    "' )  or  ( 'a' = 'a",                       # đóng ngoặc rồi or
    "\u2019 or \u20181\u2019 = \u20191",         # dấu nháy cong
    "1 and user_name (  )   =  'dbo'",
    "0x770061006900740066006F0072002000640065006C00",
    "create user name identified by pass123 temporary tablespace temp;",
    "or 2 between 1 and 3",
])
def test_real_attacks_kept(raw):
    assert attack_status(raw) == "keep"


@pytest.mark.parametrize("raw", ["a", "s", "1", "?", "@", "or", "'-'", "UEs"])
def test_fragments_quarantined(raw):
    assert attack_status(raw) in ("quarantine",)


def test_ldap_dropped():
    assert attack_status("* ( | ( mail = *  )  )") == "drop"


def test_prose_dropped():
    prose = "The group mix Cameroonian doctors foreign medical students performed free surgeries"
    assert attack_status(prose) == "drop"


def test_too_long_dropped():
    assert clean_labels(pd.DataFrame({"Sentence": ["a" * 1500], "Label": [0]}))["status"][0] == "drop"


def test_benign_kept():
    df = pd.DataFrame({"Sentence": ["O'Brien", "select the best answer"], "Label": [0, 0]})
    assert list(clean_labels(df)["status"]) == ["keep", "keep"]


@pytest.mark.parametrize("raw,expected", [
    ("1' AND SLEEP(5)#", "time_based"),
    ("' UNION ALL SELECT NULL,NULL-- ", "union_based"),
    ("' AND 1=CAST((SELECT 1) AS NUMERIC)", "error_based"),
    ("1; DROP TABLE users", "stacked"),
    ("' or '1'='1", "boolean"),
    ("admin' --", "comment_bypass"),
    ("0x770061006900740066006F0072002000640065006C00", "other_sqli"),
])
def test_attack_type(raw, expected):
    assert attack_type(raw, 1) == expected


def test_benign_type():
    assert attack_type("hello", 0) == "benign"