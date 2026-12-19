"""Làm sạch nhãn tấn công và gán nhãn loại tấn công (nhãn yếu).

Cảnh báo phương pháp: quy tắc lọc dùng chính những dấu hiệu mà mô hình sẽ học, nên
kết quả nội bộ có thể lạc quan. Đó là lý do cần các tập frozen độc lập (xem PROTOCOL.md).
"""
import re

import pandas as pd

from .normalize import normalize

# Dấu hiệu cấu trúc SQL (áp dụng trên chuỗi đã chuẩn hóa)
_KEEP = re.compile(
    r"(--|#|/\*)"
    r"|\b(select|union|insert|update|delete|drop|create|alter|grant|declare|exec|execute"
    r"|sleep|benchmark|waitfor|xp_cmdshell|load_file|utl_http|utl_inaddr)\b"
    r"|['\"]\s*\)*\s*(or|and|\|\|)"
    r"|\b(or|and)\b\s*\(*\s*['\"\w]+\s*(\(\s*\))?\s*\)*\s*(=|like|<|>|\bin\b|\bbetween\b)"
    r"|\b(or|and)\b\s*\d+\s*(between|in)\b"
    r"|\b0x[0-9a-f]{12,}"
    r"|\|\|\s*\w{3,}"
    r"|@@\w+"
    r"|\bchar\s*\(\s*\d"
)
# LDAP injection: không phải SQLi
_LDAP = re.compile(r"\(\|\(|\(objectclass|\(mail=")
_PROSE_WORD = re.compile(r"[a-z]{3,}")
_STRONG_SQL = re.compile(
    r"\b(select|union|insert|drop|exec|sleep|benchmark|waitfor|xp_cmdshell)\b")

MAX_LEN = 1000
MAX_FRAGMENT = 8  # nhãn 1 ngắn hơn mức này mà không có cấu trúc SQL -> cách ly


def has_sql_structure(raw: str) -> bool:
    n = normalize(raw)
    # /**/ bị normalize biến thành khoảng trắng nên kiểm tra thêm trên chuỗi gốc
    return bool(_KEEP.search(n)) or "/*" in raw


def attack_status(raw: str) -> str:
    """Trạng thái của một mẫu nhãn 1: keep | quarantine | drop."""
    n = normalize(raw)
    if len(raw) > MAX_LEN:
        return "drop"
    if _LDAP.search(raw):
        return "drop"
    if len(n) >= 3 and has_sql_structure(raw):
        return "keep"
    if len(n) <= MAX_FRAGMENT:
        return "quarantine"          # mảnh vụn hoặc chuỗi dò mơ hồ
    return "drop"                    # dài mà không có dấu hiệu SQL (văn xuôi, nhãn sai)


def clean_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Thêm cột 'status' (keep | quarantine | drop) cho mọi dòng."""
    status = []
    for s, y in zip(df["Sentence"], df["Label"]):
        if len(s) > MAX_LEN:
            status.append("drop")
        elif y == 1:
            status.append(attack_status(s))
        else:
            status.append("keep")
    out = df.copy()
    out["status"] = status
    return out


# --- Nhãn loại tấn công (nhãn yếu), thứ tự = độ ưu tiên ---
ATTACK_RULES = [
    ("time_based", r"sleep\(|benchmark\(|pg_sleep|waitfor delay|randomblob\(|dbms_pipe|dbms_lock\.sleep"),
    ("union_based", r"union( all)? select"),
    ("error_based", r"extractvalue|updatexml|floor\(rand|utl_inaddr|convert\(int|cast\(.*as (numeric|int)|xmltype|ctxsys|gtid_subset"),
    ("stacked", r";\s*(drop|insert|update|delete|create|exec|alter|select|waitfor|shutdown)\b"),
    ("boolean", r"\b(or|and)\b\s*\(*['\"\w]+(\(\s*\))?\)*\s*(=|like|<|>|between|\bin\b)|\b(having)\b\s*\d+="),
    ("comment_bypass", r"(--|#|/\*)"),
]
TYPES = ["benign"] + [n for n, _ in ATTACK_RULES] + ["other_sqli"]
_COMPILED = [(n, re.compile(p)) for n, p in ATTACK_RULES]


def attack_type(raw: str, label: int) -> str:
    if label == 0:
        return "benign"
    n = normalize(raw)
    for name, pat in _COMPILED:
        if pat.search(n) or (name == "comment_bypass" and "/*" in raw):
            return name
    return "other_sqli"