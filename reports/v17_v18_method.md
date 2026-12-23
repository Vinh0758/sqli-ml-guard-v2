# V17 và V18 — tìm thêm SQLi trong các yêu cầu V13 bỏ qua

Ngày 23/12/2026. Thử ngoại tuyến, không đổi dịch vụ hoặc chấm frozen. Cảnh báo bổ sung chỉ dành cho rà soát.

| Nguồn | SQLi V13 | SQLi khi thêm V18 ngưỡng thấp | Báo nhầm V13 | Báo nhầm sau bổ sung |
|---|---:|---:|---:|---:|
| vyykaaa | 110/112 | 110/112 | 0/55 | 0/55 |
| ECML | 264/292 | 270/292 | 368/3.165 | 444/3.165 |
| HTTP cũ | 53/73 | 57/73 | 19/503 | 26/503 |
| ModSec-WP | 5.307/5.308 | 5.307/5.308 | 7/53 | 7/53 |
| MicroData validation | 14/21 | 16/21 | thiếu âm | thiếu âm |

V17 thêm 3 báo nhầm trên HTTP cũ và không phát hiện thêm SQLi. V18 mặc định thêm một phát hiện trên HTTP cũ, không phát sinh báo nhầm trên năm tập. Một trường hợp chưa đủ kết luận. Giữ V13. Khoảng tin cậy 95% trong v17_v18_http.json dùng 2.000 lượt bootstrap theo khuôn. Kết quả bằng 0 trên 55 mẫu không loại trừ báo nhầm trong thực tế.

## Phương pháp

Giữ nguyên V13. Huấn luyện trên 182.727 dòng train cũ. V17 thử ba mô hình cây tăng cường từ thống kê ký tự và độ dài chuỗi. V18 thử hai SVM tuyến tính trên n-gram ký tự 2–5 toàn văn bản hoặc theo biên từ. Mỗi mô hình dùng điểm lớn nhất giữa các giá trị cùng yêu cầu. Thử ngân sách 0–4 báo nhầm bổ sung ở 344 yêu cầu âm phát triển. Tối đa hóa số phát hiện thêm trong 151 dương rồi tối thiểu hóa báo nhầm. Ngưỡng sàn ban đầu là 0,9 cho V17 và 0 cho V18.

Sau khi cả hai không tăng phát hiện trên tập phát triển và đã xem một phần khảo sát, thử hạ sàn về 0 và -10. V17 chọn lại cùng cấu hình. V18 chọn char_wb, ngưỡng khoảng -0,55, tăng từ 87 lên 92 phát hiện và giữ 13 báo nhầm trên tập phát triển. Các khảo sát đã xem qua nên chỉ dùng thăm dò. Chênh lệch giữa nguồn lớn, đặc biệt ECML thêm 76 báo nhầm để tìm thêm 6 SQLi.

## Nguồn mới và tái lập

Tải [vyykaaa/dataset-v2](https://huggingface.co/datasets/vyykaaa/dataset-v2/tree/ebbc27a3494305b56959e0e57ad69e73806c4658/data) test-00000-of-00001.parquet thành data/raw/vyy_test.parquet. Chưa xác minh nguồn gốc độc lập và giấy phép tái phân phối. Không xuất raw request. Trong 5.000 dòng, lấy 959 anomalous có loại SQL Injection hoặc SQL_Injection và 1.819 normal không có loại tấn công. Loại 1.599 ngoài phạm vi, 923 dòng trùng giá trị đã biết và gom nhóm còn 167 yêu cầu. Nhãn cấp yêu cầu có thể phản ánh thành phần ngoài query và JSON. Tệp capture_sqli_cleaned.csv của [CICIDS2017 bổ sung](https://zenodo.org/records/22730225) chứa đặc trưng luồng mạng nên không dùng.

Sau khi chuẩn bị dữ liệu đến bước 129, chạy các lệnh sau.

```powershell
.venv\Scripts\python.exe scripts/132_train_v17.py
.venv\Scripts\python.exe scripts/135_train_v18.py
.venv\Scripts\python.exe scripts/133_select_v17.py 17
.venv\Scripts\python.exe scripts/133_select_v17.py 18
.venv\Scripts\python.exe scripts/133_select_v17.py 17 --low
.venv\Scripts\python.exe scripts/133_select_v17.py 18 --low
.venv\Scripts\python.exe scripts/136_compare_http.py
```
