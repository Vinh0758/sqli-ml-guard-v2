"""Chia nội bộ theo nhóm, giữ phân bố nhãn nhị phân gần tỷ lệ gốc."""
from sklearn.model_selection import StratifiedGroupKFold

from .dataio import group_key
from .normalize import normalize


def split_kaggle(df):
    norm = df.Sentence.map(normalize)
    if norm.eq("").any() or norm.duplicated().any():
        raise ValueError("Có mẫu rỗng hoặc trùng sau chuẩn hóa.")
    if set(df.Label) != {0, 1}:
        raise ValueError("Cần cả hai nhãn 0 và 1.")
    keys = df.Sentence.map(group_key)
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    train, val = next(splitter.split(df, df.Label, groups=keys))
    overlap = set(keys.iloc[train]) & set(keys.iloc[val])
    if overlap:
        raise ValueError("Có nhóm xuất hiện ở cả hai tập.")
    parts = {"train": df.iloc[train], "val": df.iloc[val]}
    if any(part.Label.nunique() != 2 for part in parts.values()):
        raise ValueError("Một tập thiếu lớp sau chia.")
    return parts, {
        "seed": 42, "fold": 0, "n_splits": 5, "overlap_groups": len(overlap),
        **{name: {"rows": len(part), "groups": part.Sentence.map(group_key).nunique(),
                  "benign": int(part.Label.eq(0).sum()), "sqli": int(part.Label.eq(1).sum())}
           for name, part in parts.items()}
    }
