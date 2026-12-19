"""Đọc dữ liệu thô và tiện ích dùng chung cho pipeline dữ liệu."""
import re

import pandas as pd

from .normalize import normalize


def read_kaggle(path: str) -> pd.DataFrame:
    """Đọc bộ SQLi trên Kaggle (UTF-16, cột Sentence và Label)."""
    df = pd.read_csv(path, encoding="utf-16", on_bad_lines="skip")
    df.columns = [c.strip() for c in df.columns]
    df["Label"] = pd.to_numeric(df["Label"], errors="coerce")
    df = df.dropna(subset=["Sentence", "Label"])
    df = df[df["Label"].isin([0, 1])].copy()
    df["Label"] = df["Label"].astype(int)
    df["Sentence"] = df["Sentence"].astype(str)
    return df[["Sentence", "Label"]].reset_index(drop=True)


def read_lines(path: str) -> list[str]:
    """Đọc tệp văn bản thô, mỗi dòng một mẫu (an toàn với dấu phẩy và nháy kép).

    Bỏ dòng trống, dòng chú thích bắt đầu bằng '#', dòng tiêu đề 'sentence'.
    Nếu cả dòng bị bọc trong ngoặc kép (do to_csv), gỡ ngoặc và đổi "" thành ".
    """
    out = []
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        lines = [l.rstrip("\r\n") for l in f]
    if lines and lines[0].strip().lower() == "sentence":
        lines = lines[1:]
    for l in lines:
        l = l.strip()
        if not l or l.startswith("#"):
            continue
        if len(l) >= 2 and l[0] == '"' and l[-1] == '"':
            l = l[1:-1].replace('""', '"')
        out.append(l)
    return out


def group_key(s: str) -> str:
    """Khóa nhóm: chuỗi chuẩn hóa, che chữ số, để gom các mẫu chỉ khác nhau về số."""
    return re.sub(r"\d+", "0", normalize(s))