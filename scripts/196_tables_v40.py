"""Produce report-ready tables from the archived paired bootstrap results."""
import json
from pathlib import Path

REPORTS = Path(__file__).resolve().parents[1] / "reports"
LABELS = {"precision": "Precision", "recall": "Recall", "f1": "F1", "fpr": "Tỷ lệ báo nhầm"}


def fmt(row):
    if row is None:
        return "—"
    a, b = row["ci95"]
    return f'{100*row["estimate"]:.2f} [{100*a:.2f} đến {100*b:.2f}]'.replace(".", ",")


def main():
    d = json.loads((REPORTS / "v40_intervals.json").read_text())
    lines = ["# V40 – Bảng số liệu cho báo cáo", "",
             "Kết quả khảo sát trước kiểm định cuối. Mỗi ô ghi ước lượng theo phần trăm và khoảng tin cậy bootstrap 95% trong ngoặc vuông. Chênh lệch tính theo điểm phần trăm. Dấu gạch ngang chỉ chỉ số không đánh giá được.", "",
             "## Trung bình không trọng số trên sáu nguồn đủ hai lớp", "",
             "| Chỉ số | V31 | V31b | V31b trừ V31 |", "|---|---:|---:|---:|"]
    for metric, label in LABELS.items():
        lines.append(f"| {label} | " + " | ".join(fmt(r[metric]) for r in d["macro"].values()) + " |")
    for version in ("v31", "v31b"):
        lines += ["", "## "+version.upper(), "",
                  "| Nguồn | Nhóm | TP | FP | FN | TN |", "|---|---:|---:|---:|---:|---:|"]
        for source, r in d["sources"].items():
            c = r["counts"][version]
            lines.append(f'| {source} | {r["groups"]} | {c["tp"]} | {c["fp"]} | {c["fn"]} | {c["tn"]} |')
        lines += ["", "| Nguồn | Precision | Recall | F1 | Tỷ lệ báo nhầm |", "|---|---:|---:|---:|---:|"]
        for source, r in d["sources"].items():
            lines.append(f"| {source} | " + " | ".join(fmt(r["metrics"][version][k]) for k in LABELS) + " |")
    lines += ["", "## Chênh lệch F1 trung bình khi bỏ từng nguồn", "",
              "| Nguồn bỏ khỏi phép tính | V31b trừ V31 |", "|---|---:|"]
    for source, r in d["without_source"].items():
        lines.append(f"| {source} | {fmt(r)} |")
    lines += ["", "TP là số SQLi phát hiện, FP là số báo nhầm, FN là số bỏ sót và TN là số mẫu bình thường không bị cảnh báo. Web19 và Micro chỉ có mẫu dương. Khoảng suy biến ở 0 hoặc 100 chỉ phản ánh dữ liệu quan sát. Xem [phương pháp và giới hạn](v40_method.md) cùng [số lượt bootstrap hợp lệ](v40_intervals.csv)."]
    (REPORTS / "v40_tables.md").write_text("\n".join(lines)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
