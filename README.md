# SQLi Guard v2

Phát hiện tấn công SQL Injection bằng học máy và tích hợp lớp bảo vệ cho API ứng dụng web.

Thành phần dự kiến: lõi phát hiện (TF-IDF + LR/SVM, Char-CNN, cascade, giải thích), middleware FastAPI (tắt, theo dõi, chặn),
cơ sở dữ liệu sự kiện (PostgreSQL), web giám sát (FastAPI + HTML/JS), tiện ích Chrome.

## Bắt đầu

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu
python scripts/check_env.py
python -m pytest -q
copy .env.example .env
docker compose up -d
```

PostgreSQL chạy ở cổng 5433 (cổng 5432 thường bị Windows chặn). pgAdmin: http://127.0.0.1:5050

## Cấu trúc

- `src/sqliguard/`: lõi (chuẩn hóa, mô hình, cấu hình)
- `app/`: API lab và middleware; `web/`: giao diện; `extension/`: tiện ích Chrome
- `data/`: raw, interim, processed, frozen (không đưa lên Git)
- `PROTOCOL.md`: quy ước đánh giá, `NOTES.md`: nhật ký quyết định, `RISKS.md`: rủi ro

Chỉ dùng payload và sqlmap trên lab 127.0.0.1 của chính bạn.

## Rà dữ liệu Kaggle trước khi chia tập

Với tệp mặc định `data/raw/sqli.csv`, sau bước 10 chạy
`python scripts/11_audit_kaggle.py`. Bước 11 đối chiếu ba tệp CSV với
dữ liệu gốc và thống kê nhóm che chữ số trong `reports/audit_groups.json`.

Mở `data/interim/kaggle_review.jsonl` trong VS Code. Mỗi dòng là một mẫu bị
loại, cách ly hoặc có nhãn mâu thuẫn sau chuẩn hóa. Các dòng mâu thuẫn đứng
đầu. `raw_0` và `raw_1` đếm số dòng gốc mang từng nhãn cho cùng chuỗi
chuẩn hóa. `Label` là nhãn bước 10 giữ lại sau loại trùng.
Ghi quyết định rà tay ở tệp riêng vì bước 11 tạo lại danh sách mỗi lần chạy.

## Chia tập nội bộ

Chạy `python scripts/20_split_kaggle.py` để xem trước trên `kaggle_clean.csv`.
Script lấy lần chia đầu tiên của StratifiedGroupKFold với 5 phần, seed 42,
phân tầng theo nhãn 0/1 và gom nhóm theo chuỗi chuẩn hóa đã che chữ số.
Tỷ lệ mục tiêu là 80% train và 20% validation. Script kiểm tra giao nhóm
và sự hiện diện của cả hai lớp ở mỗi tập.

Sau khi rà tay và cập nhật dữ liệu sạch nếu cần, thêm `--write` để ghi
`kaggle_train.csv`, `kaggle_val.csv` và `kaggle_split.json` vào `data/processed/`.
Script chia tập không tự áp dụng ghi chú rà tay. Bước 10 đã tích hợp 11 quyết định được duyệt ngày 19/12/2026.

## Đối chứng Kaggle

Sau bước 20 với `--write`, chạy `python scripts/30_baseline.py`.
TF-IDF ký tự 3–5 chỉ học từ train. Logistic Regression và LinearSVC dùng
ngưỡng mặc định. Hai pipeline lưu ở `models/kaggle_{lr,svm}.joblib`.
Xem `reports/kaggle_baseline.json` để đối chiếu với quy tắc cấu trúc
đã dùng khi lọc. Khoảng tin cậy 95% lấy theo phân vị của 2.000 lần
bootstrap theo nhóm validation. Khi không quan sát thấy báo nhầm,
bootstrap không ước lượng được rủi ro báo nhầm trên dữ liệu mới.
Mendeley chỉ được thống kê riêng bằng `python scripts/12_audit_mendeley.py`.

## Giao diện rà nhãn Zenodo

Sau bước 14, chạy `.venv\Scripts\python.exe web/review.py` tại thư mục dự án,
đợi thông báo khởi động và mở http://127.0.0.1:8765. Chỉ chạy một phiên.
Dùng Ctrl+C để dừng nếu khởi chạy trong terminal.

Bấm **Lưu và xem giải thích** để lưu nhãn và ghi chú vào
`data/interim/zenodo_manual.csv`. Bản nháp chưa lưu sẽ mất khi tải lại.
Nhãn đã lưu bị khóa trên giao diện để giữ đánh giá đầu tiên. Nếu bấm nhầm,
ghi nhận riêng mã mẫu và lý do điều chỉnh. Không sửa CSV khi đang chạy.
CSV xuất từ trình duyệt chỉ có mã, nhãn đã lưu, dự đoán và giải thích
cho mẫu đã rà. LR và SVM dùng 1 cho cảnh báo, 0 cho không cảnh báo.
Thông tin che tự động có thể chưa đầy đủ, chỉ xem tại máy cá nhân.

## Bước 40 — Char-CNN đa nhiệm

Cài PyTorch CPU như phần đầu README. Sau khi ghi tập ở bước 20, chạy
`python scripts/40_train_charcnn.py`. Script kiểm tra lại nội dung hai CSV,
học bảng ký tự từ train và lưu `models/kaggle_charcnn.pt` tại máy.
Kết quả kiểm tra sau khi nạp lại và đánh giá nằm ở `reports/kaggle_charcnn.json`.

Cấu hình thử nghiệm đầu tiên dùng seed 42, 10 epoch, batch 64, AdamW
với tốc độ học 0,003. Mỗi ký tự được biểu diễn bằng 24 số. Ba nhánh tích chập
có độ rộng 3, 5, 7 với 32 kênh mỗi nhánh, lấy cực đại theo vị trí và dropout 0,2.
Tác vụ chính dùng BCE với logits, ngưỡng dự đoán 0,5 sau sigmoid.
Tác vụ phụ dùng cross-entropy hệ số 0,3 trên các mẫu SQLi của train.

Ma trận loại có hàng là nhãn yếu và cột là dự đoán của đầu phụ trên cả
160 mẫu SQLi validation, kể cả khi đầu chính bỏ sót. Không dùng kết quả này
thay đánh giá trên Gold. Không có mẫu stacked trong validation. Chỉ số nhị phân
dùng 2.000 lần bootstrap theo nhóm như bước 30. Chưa chọn ngưỡng triển khai.
