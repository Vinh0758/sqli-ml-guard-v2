import pytest
from sqliguard.normalize import normalize


@pytest.mark.parametrize("raw,expected", [
    ("UnIoN SeLeCt", "union select"),                          # chữ hoa thường
    ("1'%20OR%201=1", "1'or 1=1"),                             # URL encode
    ("%2527", "'"),                                            # mã hóa kép
    ("%u004C%u0061%u0070%u0027%u0020%u004F%u0052%u00201=1", "lap'or 1=1"),  # %uXXXX
    ("Lap%00%27 OR 1=1", "lap'or 1=1"),                        # byte NUL
    ("S%E%L%E%C%T 1", "select 1"),                             # % lẻ chèn giữa chữ
    ("UNION/**/SELECT", "union select"),                       # chú thích thay khoảng trắng
    ("\u2019 or \u20181\u2019=\u20191", "'or'1'='1"),          # dấu nháy cong
    ("admin\u2013 x", "admin--x"),                             # gạch ngang dài
    ("&quot;a&quot; or &apos;1&apos;", '"a"or\'1\''),          # HTML entity
])
def test_normalize_cases(raw, expected):
    assert normalize(raw) == expected


def test_idempotent_on_plain_text():
    s = "tim quan ca phe gan Ha Dong"
    assert normalize(normalize(s)) == normalize(s)


def test_non_string_input():
    assert normalize(123) == "123"
