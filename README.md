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
