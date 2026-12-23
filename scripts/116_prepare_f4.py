"""Create a local, unscored Vietnamese benign F4 supplement. Never overwrite it."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import random
import runpy
import sqlite3

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
dev = runpy.run_path(str(ROOT / "scripts/113_http_v10.py"))
prior = dev["prior"]
from sqliguard.dataio import group_key

TOPICS = ["cà phê rang xay", "bàn phím cơ", "bánh mì lúa mạch", "máy ảnh cũ",
          "sổ tay A5", "áo khoác trẻ em", "trà ô long", "vải cotton", "đèn đọc sách",
          "kính bơi", "loa Bluetooth", "sách lập trình"]
PATTERNS = [
    "Tìm {x} gần Hồ Tây", "Giá {x} hôm nay là bao nhiêu?", "So sánh {x} loại A & B",
    "Mình muốn đổi {x} đã đặt hôm qua.", "Đánh giá {x} [bản mới]", "Giỏ hàng > {x}",
    "Báo giá: {x} (đã gồm VAT)", "Có {x} ở chi nhánh Đà Nẵng không?",
    "Cửa hàng O'Brian còn {x} chứ?", "Thêm {x} vào danh sách 'mua sau'",
    "Không nhận được thông báo về {x}!", "Chọn mục “{x}” rồi nhấn Select",
    "Mã ưu đãi #SALE cho {x}", "Cần mua {x} — giao trước 17:00",
    "Ảnh minh họa {x}.jpg", "Hướng dẫn bảo quản {x} tại nhà",
    "Bấm Update để sửa số lượng {x}", "Đổi tên nhóm từ {x} sang Hàng mẫu",
    "Tại sao {x} tăng giá 15%?", "Phiếu nhập kho / {x} / tháng 12",
    "Ghi chú nội bộ: {x} + phí giao hàng", "Đã thử {x} rồi, rất hài lòng 😊",
    "Hóa đơn điện tử cho đơn {x}", "Lỗi khi dùng nút Delete ở mục {x}",
    "Danh mục {x} -- xem thêm",
]


def build():
    return [{"text": pattern.format(x=x), "group": i, "label": 0}
            for i, pattern in enumerate(PATTERNS) for x in TOPICS]


def main():
    folder = ROOT / "data/frozen"
    folder.mkdir(exist_ok=True)
    path = folder / "f4_vi_v1.jsonl"
    rows = build()
    keys = [group_key(row["text"]) for row in rows]
    if len(set(keys)) != len(rows):
        raise ValueError("Duplicated frozen group")
    excluded = dev["exclude"]()
    with np.load(ROOT / "data/processed/v10/dev.npz") as cache:
        fingerprints = set(cache["keys"].tolist())
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("SELECT COUNT(*) FROM prior").fetchone()[0] != 2715700:
            raise ValueError("Incomplete inventory")
        for k in keys:
            h = prior["digest"](k)
            if k in excluded or h.hex() in fingerprints or db.execute(
                    "SELECT 1 FROM prior WHERE k=?", (h,)).fetchone():
                raise ValueError("Frozen overlap")
    payload = "".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows).encode()
    digest = hashlib.sha256(payload).hexdigest()
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError("Frozen data changed, use a new version")
    else:
        with path.open("xb") as out:
            out.write(payload)
    review = sorted(random.Random(42).sample(range(len(rows)), len(rows)//10))
    pd.DataFrame(dict(row=review, text=[rows[i]["text"] for i in review])).to_csv(
        ROOT / "data/interim/f4_vi_review.csv", index=False, encoding="utf-8-sig")
    report = dict(version="f4_vi_v1", rows=len(rows), patterns=len(PATTERNS),
                  sha256=digest, overlap=0, ai_assisted=True, review_sample=len(review),
                  status="unscored_pending_human_review")
    print(report)
    (ROOT / "reports/f4_vi_manifest.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
