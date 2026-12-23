# V14 và V15 — phân mức ưu tiên của cảnh báo V13

Ngày 23/12/2026. Giữ V13 làm mốc. Không triển khai, không chấm frozen.

## Kết quả

| Nguồn | V13 cảnh báo | V14 ưu tiên cao | V15 ưu tiên cao |
|---|---:|---:|---:|
| Amazon Mỹ | 3.723 | 3.360 | 2.027 |
| Wayfair | 27 | 25 | 12 |
| Amazon Nhật (chọn cấu hình) | 497 | 497 | 487 |
| HTTP cũ, 73 dương | 53 | 53 | 52 |
| HTTP cũ, 503 âm | 19 | 19 | 18 |
| ModSec-WP, 5.308 dương | 5.307 | 5.306 | 5.299 |
| ModSec-WP, 53 âm | 7 | 7 | 7 |
| MicroData validation, 21 dương | 14 | 14 | 14 |
| HTTP Params, 773 dương | 773 | 773 | 773 |

Mọi cảnh báo ngoài mức cao vẫn cần rà soát. Tổng cảnh báo và số bỏ sót của cả hai hàng cộng lại bằng V13 theo thiết kế. V15 hạ ưu tiên 1 SQLi HTTP cũ, 8 ModSec-WP và 14 Mendeley. Không dùng riêng mức cao để chặn. Không khẳng định giảm báo nhầm vì nhãn mua hàng chưa được kiểm chứng. Xem v14_evaluation.json và v15_evaluation.json cho khoảng tin cậy 95% theo bootstrap 2.000 lần trên khuôn, seed 42.

## Phương pháp

Dùng lại bộ lọc của [khảo sát mua hàng](shopping_survey.md). Tách theo thị trường sau loại trùng group_key. Các khuôn gần nhau vẫn có thể xuyên tập. Các nguồn đã được khảo sát ở V13 nên kết quả chỉ có tính thăm dò.

Mỗi phiên bản thử 15 cấu hình cây tăng cường trên 54.109 dòng fit V9 và 14.999 truy vấn Amazon ES gán nhãn âm yếu với trọng số 0, 0,1, 0,5, 1 hoặc 3. Trọng số 0 loại hẳn ES. Đặc trưng gồm khoảng cách tới ngưỡng V13, hai logit nền và độ lệch chuẩn điểm CNN. Chỉ xét trường được V13 cảnh báo, lấy điểm ưu tiên cao nhất theo yêu cầu.

V14 giữ toàn bộ dương từng phát hiện trên phần phát triển Kaggle, RbSQLi, Mendeley và HTTP. Sau khi cả 15 cấu hình giữ nguyên 497 cảnh báo Nhật, V15 cho phép chuyển 1% làm tròn lên mỗi nguồn, luôn giữ ít nhất một dương ở mức cao. Chọn ngưỡng lớn nhất thỏa điều kiện, ưu tiên ít cảnh báo cao trên Amazon Nhật rồi HTTP âm, sau đó trọng số và số lá nhỏ hơn. V14 chọn đối chứng không dùng ES, 3 lá. V15 chọn trọng số 0,1 và 7 lá. Thứ tự positive_review trong báo cáo chọn cấu hình theo bốn nguồn nói trên.

## Tái lập

Dùng môi trường, dữ liệu và mô hình nền từ các bước 118–124. Chạy lần lượt từ thư mục dự án.

```powershell
.venv\Scripts\python.exe scripts/125_cache_v14.py
.venv\Scripts\python.exe scripts/126_train_v14.py 14
.venv\Scripts\python.exe scripts/126_train_v14.py 15
.venv\Scripts\python.exe scripts/127_evaluate_v14.py
```
