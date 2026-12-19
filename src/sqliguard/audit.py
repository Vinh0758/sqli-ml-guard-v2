"""Đối chiếu dữ liệu Kaggle trước khi chia tập, không thay đổi nhãn."""
import pandas as pd

from .dataio import group_key
from .normalize import normalize


def audit_kaggle(raw, clean, dropped, quarantine):
    counts = raw.groupby(raw.Sentence.map(normalize)).Label.value_counts().unstack(
        fill_value=0
    ).reindex(columns=[0, 1], fill_value=0)
    counts = counts[counts.index != ""]
    counts.columns = ["raw_0", "raw_1"]
    parts = {"drop": dropped, "quarantine": quarantine, "keep": clean}
    rows = pd.concat([
        frame[["Sentence", "Label"]].assign(status=status)
        for status, frame in parts.items()
    ], ignore_index=True)
    rows["norm"] = rows.Sentence.map(normalize)
    if rows.norm.duplicated().any() or set(rows.norm) != set(counts.index):
        raise ValueError("Ba tệp sau lọc bị trùng, thiếu hoặc thừa mẫu sau chuẩn hóa.")
    if not rows.set_index(["Sentence", "Label"]).index.isin(
        raw.set_index(["Sentence", "Label"]).index
    ).all():
        raise ValueError("Câu hoặc nhãn không khớp dữ liệu gốc.")
    rows = rows.join(counts, on="norm")
    rows["conflict"] = (rows.raw_0 > 0) & (rows.raw_1 > 0)
    review = rows[rows.status.ne("keep") | rows.conflict].sort_values(
        "conflict", ascending=False, kind="stable"
    )
    groups = clean.groupby(clean.Sentence.map(group_key)).Label
    summary = {
        "clean_rows": len(clean),
        "clean_groups": groups.ngroups,
        "mixed_label_groups": int((groups.nunique() > 1).sum()),
        "raw_conflicts": int(rows.conflict.sum()),
        "clean_conflicts": int((rows.conflict & rows.status.eq("keep")).sum()),
        "review_rows": len(review),
    }
    return summary, review
