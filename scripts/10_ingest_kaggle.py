"""Đọc bộ SQLi Kaggle, loại trùng, làm sạch nhãn, gán nhãn loại tấn công.

Chạy:  python scripts/10_ingest_kaggle.py [--src data/raw/sqli.csv]
Ra:    data/interim/kaggle_clean.csv, kaggle_quarantine.csv, kaggle_dropped.csv
       reports/audit_kaggle.txt
"""
import argparse
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from sqliguard.dataio import read_kaggle  # noqa: E402
from sqliguard.labeling import attack_type, clean_labels  # noqa: E402
from sqliguard.normalize import normalize  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--src", default=os.path.join(ROOT, "data", "raw", "sqli.csv"))
args = ap.parse_args()

if not os.path.exists(args.src):
    sys.exit(f"Không thấy tệp: {args.src}\nHãy chép sqli.csv (bộ Kaggle) vào data/raw/")

df = read_kaggle(args.src)
n_raw = len(df)
lines = [f"Tệp: {args.src}", f"Dòng hợp lệ sau khi đọc UTF-16 và bỏ dòng thiếu: {n_raw}",
         f"Phân bố nhãn:\n{df['Label'].value_counts().to_string()}"]

# loại trùng SAU khi chuẩn hóa
df["norm"] = df["Sentence"].map(normalize)
df = df[df["norm"].str.len() > 0].drop_duplicates(subset="norm").drop(columns="norm")
lines.append(f"Sau loại trùng và rỗng: {len(df)} (loại {n_raw - len(df)})")

df = clean_labels(df)
# Quyết định rà Kaggle ngày 19/12/2026, chỉ áp dụng cho đúng mẫu đã duyệt.
reviewed = {
    " ( sqlvuln ) ", "031003000270000", "@variable", ",@variable",
    "procedure", "bfilename", "to_timestamp_tz", "tz_offset",
    "'sqlattempt1", " ( sqlattempt2 ) ", " or  ( EXISTS ) ",
}
mask = df.Sentence.isin(reviewed) & df.Label.eq(1) & df.status.eq("drop")
df.loc[mask, "status"] = "quarantine"
lines.append(f"Chuyển từ drop sang quarantine theo rà soát: {mask.sum()}")
lines.append("Trạng thái sau làm sạch nhãn:\n" + df.groupby(["Label", "status"]).size().to_string())

interim = os.path.join(ROOT, "data", "interim")
os.makedirs(interim, exist_ok=True)
df[df.status == "quarantine"][["Sentence", "Label"]].to_csv(
    os.path.join(interim, "kaggle_quarantine.csv"), index=False, encoding="utf-8")
df[df.status == "drop"][["Sentence", "Label"]].to_csv(
    os.path.join(interim, "kaggle_dropped.csv"), index=False, encoding="utf-8")

clean = df[df.status == "keep"].copy()
clean["type"] = [attack_type(s, y) for s, y in zip(clean["Sentence"], clean["Label"])]
clean["source"] = "kaggle"
clean[["Sentence", "Label", "type", "source"]].to_csv(
    os.path.join(interim, "kaggle_clean.csv"), index=False, encoding="utf-8")
lines.append(f"Giữ lại: {len(clean)}")
lines.append("Phân bố loại tấn công (nhãn yếu):\n" + clean["type"].value_counts().to_string())

os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
with open(os.path.join(ROOT, "reports", "audit_kaggle.txt"), "w", encoding="utf-8") as f:
    f.write("\n\n".join(lines) + "\n")
print("\n\n".join(lines))
print("\nMở data/interim/kaggle_dropped.csv và kaggle_quarantine.csv để rà tay trước khi dùng tiếp.")
