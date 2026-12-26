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

- [Tài liệu đồ án](Tai_lieu/README.md) gồm báo cáo Word, slide PowerPoint và hướng dẫn thuyết trình.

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

## Bước 50 — Cascade LR và Char-CNN

Sau bước 30 và 40, chạy `python scripts/50_eval_cascade.py`.
Script kiểm tra lại hai tập rồi ghi `reports/kaggle_cascade.json`.
Tầng LR chuyển mẫu có điểm nằm trong khoảng thử nghiệm (kể cả hai đầu)
sang Char-CNN. Mỗi tầng quyết định với ngưỡng 0,5. Điểm trả về thuộc
mô hình đã quyết định, chưa hiệu chỉnh để so sánh giữa hai tầng.
Chỉ có nhãn loại khi CNN quyết định mẫu là SQLi.

| Khoảng LR | Mẫu qua CNN | Báo nhầm | Bỏ sót |
|---|---:|---:|---:|
| 0,1–0,9 | 99 | 3 | 1 |
| 0,2–0,8 | 59 | 0 | 1 |
| 0,3–0,7 | 41 | 0 | 6 |

Thử trên 759 mẫu validation Kaggle. cnn_calls đếm số mẫu chuyển tầng.
fixed và introduced đếm lỗi được sửa và lỗi mới so với LR. Khoảng tin cậy
95% dùng 2.000 lần bootstrap theo nhóm. Mỗi mô hình được làm nóng 20 lượt
rồi đo từng đầu vào theo cùng thứ tự ngẫu nhiên một lần, không tính HTTP
hay tải trọng số. Thời gian phụ thuộc tải máy. Không suy ra hiệu năng triển khai
hoặc chọn ngưỡng chặn từ lần đo này.

## Bước 60 — Giải thích quyết định nhị phân

Mở `reports/xai_demo.html` bằng trình duyệt để xem bốn ví dụ minh họa do AI soạn.
Dùng chuột hoặc phím Tab để đọc đóng góp tại mỗi vị trí. Tạo lại bằng
`python scripts/60_explain.py` sau bước 30 và 40, dùng khoảng LR 0,2–0,8
như một cấu hình nghiên cứu. Không cần chạy máy chủ.

Hàm `sqliguard.explain.explain(cascade, text)` trả vị trí trên chuỗi chuẩn hóa,
đầu gồm và cuối không gồm, giới hạn 1.000 ký tự sau chuẩn hóa. Với LR, mỗi
trọng số nhân TF-IDF được chia đều theo số lần xuất hiện và độ dài cụm ký tự.
Cộng các đóng góp với hệ số chặn thu được logit. Với CNN, giữ nguyên tầng
quyết định và thay từng đoạn không chồng lấn dài tối đa 5 ký tự bằng mã UNK.
Hiệu điểm phụ thuộc cách che, có thể chịu ảnh hưởng của tương tác giữa các
đoạn, không cộng được như LR. Không giải thích đầu phân loại loại tấn công.

Báo cáo `reports/kaggle_xai.json` đo thời gian quyết định kèm giải thích,
từng mẫu trên CPU, chưa gồm HTTP. Kiểm tra tính nhất quán không chứng minh
nhãn đúng hay quan hệ nhân quả. Chỉ dùng cho phân tích nội bộ.

## Bước 70 — Middleware dùng chung và cửa hàng demo

Chạy `python app/demo.py` sau bước 30 và 40. Mở http://127.0.0.1:8767
để tìm sản phẩm qua GET /products và thử gửi góp ý qua POST /feedback.
Cửa hàng dùng dữ liệu giả trong bộ nhớ. Không lưu góp ý. Khi chạy từ
terminal, dùng Ctrl+C để dừng. Chỉnh GUARD_MODE rồi khởi động lại để đổi chế độ.

Ứng dụng FastAPI khác có thể thêm lớp bảo vệ khi đã đặt src trên PYTHONPATH.
Biến model là bộ phân loại đã nạp một lần như ví dụ trong app/demo.py.
Mỗi ứng dụng tự quản lý cấu hình và trọng số.

```python
from sqliguard.middleware import SQLiGuardMiddleware

app.add_middleware(SQLiGuardMiddleware, model=model, mode="monitor")
```

- off bỏ qua kiểm tra. monitor ghi cảnh báo từ TH_MONITOR và chuyển yêu cầu tiếp.
- block trả 403 từ TH_BLOCK, ghi cảnh báo ở khoảng giữa hai ngưỡng.
- Kiểm tra các giá trị query lặp và chuỗi trong JSON lồng nhau. Dùng điểm cao nhất.
  Chưa kiểm tra khóa JSON, header, cookie, form, file hoặc đường dẫn.
- Giới hạn thử nghiệm là 64 KiB riêng cho query và JSON, 128 giá trị chuỗi
  không rỗng, 1.000 ký tự mỗi giá trị. Khi vượt giới hạn, JSON lỗi hoặc
  bộ phân loại lỗi, monitor ghi incomplete và cho qua. block trả 413/414,
  400 hoặc 503 tương ứng. API vẫn cần kiểm tra đầu vào và dùng SQL tham số hóa.
- Sự kiện nằm trong request.state.sqliguard và nhật ký cảnh báo của ứng dụng.
  Middleware không ghi nội dung gốc. Chưa nối PostgreSQL hay Chrome.
  Khoảng chuyển tầng 0,2–0,8 chỉ dùng thử. Điểm LR và CNN chưa hiệu chỉnh chung.

## Bước 80 — Hai cách tích hợp và Dashboard nội bộ

Chạy các lệnh từ thư mục dự án với môi trường Python đã kích hoạt. Cần
các trọng số cục bộ của bước 30 và 40, tệp .env, PostgreSQL với bảng
guard_events trong db/init.sql. Cài lại requirements.txt để có httpx.
Docker Compose hiện chỉ quản lý cơ sở dữ liệu và pgAdmin.

```powershell
python -m pip install -r requirements.txt
docker compose up -d postgres
python web/dashboard.py
```

Mở http://127.0.0.1:8768 bằng tài khoản admin. Đặt GUARD_ADMIN_PASSWORD
trong .env trước khi chạy hoặc dùng mật khẩu tự tạo lần đầu trong
data/interim/dashboard.key. Đọc bằng lệnh sau tại máy cá nhân, không chia sẻ
mật khẩu hay đưa tệp này vào Git.

```powershell
Get-Content data/interim/dashboard.key
```

Mở terminal riêng cho mỗi tiến trình dưới đây. Chọn một đường tích hợp cho
mỗi ứng dụng để tránh kiểm tra và đếm hai lần.

### A. Middleware FastAPI

Chạy `python app/demo.py` rồi mở http://127.0.0.1:8767. Với FastAPI khác,
gọi `protect(app, models_dir, "middleware")` từ sqliguard.runtime trước khi
khởi động. models_dir là pathlib.Path chứa hai trọng số tin cậy. Hàm này
cấu hình Host cho localhost. Dùng middleware trực tiếp nếu cần tùy chỉnh.

### B. Reverse Proxy thử nghiệm

```powershell
python -m uvicorn app.demo:shop --factory --port 8770 --host 127.0.0.1 --no-access-log
# Terminal khác
python app/proxy.py
```

Mở http://127.0.0.1:8769. Cổng 8770 chỉ dành cho ứng dụng đích chưa có
middleware. Có thể thay ứng dụng đích bằng HTTP server khác trên loopback
và đặt GUARD_UPSTREAM_PORT trong .env. Không dùng cổng Dashboard làm đích.
Bản thử nghiệm chỉ hỗ trợ HTTP thông thường, giới hạn thân yêu cầu 64 KiB,
phản hồi 8 MiB, chưa hỗ trợ WebSocket, nội dung yêu cầu nén hoặc streaming.
Cổng đích vẫn truy cập trực tiếp được trên máy. Chưa dùng cho mạng công cộng.

### Giám sát

Dashboard chỉ đọc, dùng HTTP Basic trên máy cá nhân. GET /api/summary trả
số đếm 24 giờ và tối đa 30 cảnh báo, lần chặn hoặc lượt kiểm tra chưa đủ.
Mỗi lượt được ghi một dòng khi guard hoạt động, kể cả khi cho qua. Chỉ lưu
thông tin quyết định, không lưu chuỗi nhập, IP, đường dẫn hay nội dung JSON.
Độ trễ chỉ đo phần kiểm tra. Nếu PostgreSQL lỗi, quyết định bảo vệ vẫn có
hiệu lực, nhật ký cục bộ báo lỗi và thống kê có thể thiếu. Chưa có hàng đợi
ghi lại hoặc chính sách tự dọn dữ liệu. Không dùng mật khẩu admin cho tiện ích.

## Bước 65 — Đánh giá mở rộng V1

Xem [phụ lục Word](Tai_lieu/Word/Phu_luc_danh_gia_mo_rong_V1.docx) và
[kết quả theo nguồn](reports/expanded_v1.json). Không dùng các nguồn đã khảo sát
để thay thế frozen. Không huấn luyện lại hoặc chọn lại ngưỡng ở bước này.

Sau các bước 10–14, 20, 30 và 40, đặt năm tệp JSON từ
[trucmtnguyen, Lazada 2024](https://huggingface.co/datasets/trucmtnguyen/multimodal-product-reviews-lazada/tree/main)
trong data/raw với tiền tố lazada_ lần lượt cho babies_toys, electronic,
fashion, health_beauty, home_lifestyle. Chỉ khảo sát nội bộ theo CC BY-NC-ND 4.0,
không đưa dữ liệu nguồn lên Git. Chạy `python scripts/65_evaluate_sources.py`.
Mendeley chỉ đối chiếu nhãn gốc, giữ ngoài huấn luyện. Zenodo và Lazada chỉ
thống kê số cảnh báo. Phần rà tay Zenodo phụ thuộc tiến độ tại máy.
Bootstrap ghép cặp theo nhóm, 2.000 lần với seed 42, gộp nhóm có cùng
ma trận đếm để giảm chi phí. Khoảng tin cậy có thể lệch nhẹ so với bước 50
do cách lấy mẫu ngẫu nhiên. Không quy đổi mẫu số bằng 0 thành chỉ số 0.

## Thí nghiệm V2 — tách biệt với dịch vụ V1

Xem [nguồn dữ liệu, phạm vi và quy trình tái lập](reports/v2_method.md).
V2 sử dụng 19.035 mẫu train gồm 3.035 Kaggle, 12.000 RbSQLi V3 và 4.000 tiêu đề
Wikipedia tiếng Việt giả định là truy vấn tìm kiếm hợp lệ. So sánh trên cùng
469.523 mẫu cho mỗi phiên bản, không cộng số lượt dự đoán thành số mẫu.

- [Số liệu V1](reports/comparison_v1.json) và [số liệu V2](reports/comparison_v2.json)
- [Phụ lục kết quả V1 và V2](Tai_lieu/Word/So_sanh_SQLi_Guard_V1_V2.docx)
- [Thống kê phân tách](reports/v2_split.json) và [lịch sử huấn luyện](reports/v2_training.json)

Không dùng nguồn khảo sát làm frozen. Không tự đổi trọng số của dịch vụ đang chạy.

## Thí nghiệm V3 — ngưỡng chuyển tầng

Xem [báo cáo V3](reports/v3_method.md). Chạy sau các bước V2. Cài thêm pyarrow
từ requirements.txt. Tải [tệp Parquet HTTP](https://huggingface.co/datasets/notesbymuneeb/ai-waf-dataset/resolve/main/data/train-00000-of-00001.parquet)
vào data/raw/http_waf.parquet. Bước 79 dùng ZIP Zenodo của bước 13.

```powershell
python scripts/76_cache_v3.py
python scripts/77_select_v3.py
python scripts/78_http_v3.py
python scripts/79_forms_v3.py
```

Bước 76 kiểm tra trọng số và số cảnh báo V2, tạo bộ nhớ đệm cục bộ.
Bước 77 chọn khoảng chuyển tầng, ghi models/v3/routing.json. Dùng
`sqliguard.routing.load_candidate(Path("models"))` để nạp thử nghiệm
với các trọng số V2 đã kiểm tra. Không thay thế cấu hình của dịch vụ.
Bước 78 và 79 chỉ phân tích ngoại tuyến, không phát lại lưu lượng.

## Tiện ích Chrome dành cho quản trị viên

[Tải SQLi Guard 0.1.0 dạng ZIP](https://github.com/Vinh0758/sqli-ml-guard-v2/raw/refs/heads/main/dist/sqliguard-extension-v0.1.0.zip) · [So sánh bốn cấu hình mô hình](reports/deployment_comparison.md)

1. Chạy Dashboard bằng `python web/dashboard.py` trên máy có Chrome và cấu hình PostgreSQL của dự án. Mở [Dashboard](http://127.0.0.1:8768/) với tài khoản `admin`. Mật khẩu lấy từ `GUARD_ADMIN_PASSWORD` hoặc tệp cục bộ `data/interim/dashboard.key` khi chưa đặt biến này.
2. Giải nén ZIP vào thư mục cố định. Vào `chrome://extensions`, bật chế độ nhà phát triển, chọn **Tải tiện ích đã giải nén** và chọn thư mục chứa manifest.json. Đây là bản cài thủ công qua GitHub.
3. Trên Dashboard, chọn **Tạo mã ghép nối**. Nhập mã trong cửa sổ tiện ích trong vòng 5 phút. Chọn **Cập nhật danh sách** trên Dashboard để đối chiếu số thiết bị.
4. Chọn **Thu hồi** trước khi gỡ tiện ích hoặc khi mất quyền kiểm soát thiết bị. Token trong bộ nhớ cục bộ của Chrome có hiệu lực tới khi thu hồi. Máy chủ lưu giá trị băm trong data/interim/devices.db.

Tiện ích chỉ đọc tổng hợp 24 giờ tại 127.0.0.1 cổng 8768 trên cùng máy. Không đọc lịch sử duyệt web hay nội dung trang. Số trên biểu tượng cộng số cảnh báo và số đã chặn. Dấu ! báo lỗi cập nhật. Tiện ích kiểm tra mỗi phút khi Chrome hoạt động, chỉ thông báo khi thấy cảnh báo hoặc lượt chặn mới trong 5 sự kiện gần nhất. Có thể bỏ lỡ thông báo khi nhiều sự kiện đến cùng lúc. Dashboard hiển thị tối đa 30 sự kiện gần nhất cần chú ý.

Kiểm thử bằng `node --test tests/extension.test.js` và `python -m pytest -q`. Tạo lại ZIP bằng `python scripts/82_package_extension.py`.
