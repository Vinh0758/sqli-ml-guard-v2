"""Chuẩn hóa chuỗi đầu vào trước khi đưa vào mô hình.

Mỗi bước tương ứng một kỹ thuật né tránh đã biết. Hàm này nằm trong pipeline mô
hình nên huấn luyện và suy luận luôn dùng cùng một cách chuẩn hóa.
"""
import html
import re
import urllib.parse

_U_ESC = re.compile(r"%u([0-9a-fA-F]{4})")
_LONE_PCT = re.compile(r"%(?![0-9a-fA-F]{2})")
_INLINE_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_WS = re.compile(r"\s+")
_SPACE_AROUND_PUNCT = re.compile(r"\s*([^\w\s])\s*")

# Ký tự Unicode trông giống dấu nháy / gạch ngang
_CONFUSABLES = {
    "\u2019": "'", "\u2018": "'", "\u2032": "'", "\uff07": "'", "\u02bc": "'",
    "\u201c": '"', "\u201d": '"',
    "\u2013": "--", "\u2014": "--",
}


def _unquote_u(s: str) -> str:
    return _U_ESC.sub(lambda m: chr(int(m.group(1), 16)), s)


def normalize(s: str) -> str:
    s = str(s)
    for _ in range(3):  # chống mã hóa kép/ba
        d = _unquote_u(urllib.parse.unquote_plus(s))
        if d == s:
            break
        s = d
    s = html.unescape(s)
    for k, v in _CONFUSABLES.items():
        s = s.replace(k, v)
    s = s.replace("\x00", "")        # byte NUL chèn trước dấu nháy
    s = _LONE_PCT.sub("", s)         # '%' lẻ xen giữa chữ (kiểu S%E%L%E%C%T)
    s = s.lower()
    s = _INLINE_COMMENT.sub(" ", s)  # /**/ dùng như khoảng trắng
    s = _WS.sub(" ", s)
    s = _SPACE_AROUND_PUNCT.sub(r"\1", s)
    return s.strip()
