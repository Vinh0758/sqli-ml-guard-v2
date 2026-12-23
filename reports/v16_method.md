# V16 — hiệu chỉnh cảnh báo bằng mạng nơ-ron

Ngày 23/12/2026. Chưa triển khai, chưa chấm frozen. Giữ V13 làm mốc.

| Nguồn | SQLi phát hiện V13 → V16 | Báo nhầm V13 → V16 |
|---|---:|---:|
| ECML/PKDD | 264 → 264 / 292 | 368 → 346 / 3.165 |
| HTTP cũ | 53 → 53 / 73 | 19 → 19 / 503 |
| ModSec-WP | 5.307 → 5.306 / 5.308 | 7 → 7 / 53 |
| MicroData validation | 14 → 14 / 21 | thiếu âm |
| HTTP Params | 773 → 773 / 773 | thiếu âm |
| Kaggle | 79 → 79 / 79 | 10 → 8 / 296 |
| RbSQLi | 23.668 → 23.668 / 23.668 | 218 → 198 / 65.373 |
| Mendeley | 8.845 → 8.842 / 9.279 | 5.070 → 4.834 / 9.309 |

Amazon Mỹ giảm từ 3.723 xuống 3.011 cảnh báo và Wayfair từ 27 xuống 25. Hai bộ này không có nhãn SQLi nên chưa xác nhận từng cảnh báo sai. Mendeley có câu SQL đầy đủ. Các nguồn cũ đã được xem nhiều lần. ECML chỉ dùng khảo sát sau khóa ngưỡng. Xem v16_evaluation.json để tra thay đổi trên cùng mẫu và khoảng tin cậy 95% theo bootstrap 2.000 lần theo khuôn.

## Thiết kế và lựa chọn

Giữ nguyên mô hình nền. Chuẩn hóa khoảng cách đến ngưỡng V13, logit CNN và LR, độ lệch chuẩn điểm CNN. Thử ba kiến trúc MLP trên 54.109 mẫu fit V9, có hoặc không thêm 14.999 truy vấn Amazon ES gán nhãn âm yếu. Sáu mạng, 216 lượt so sánh gồm cả đối chứng lặp. Seed 42.

Ban đầu yêu cầu giữ số dương phát hiện của từng nguồn phát triển. Khi hiệu chỉnh hai chiều chưa vượt V13, thử cho phép giảm tối đa 1% tương đối trên Mendeley và thêm phương án chỉ giảm điểm khi đầu ra MLP dưới 0,01. Giới hạn 13 báo nhầm HTTP và giữ ít nhất 87 phát hiện HTTP. Tối thiểu hóa trung bình tỷ lệ cảnh báo âm trên Kaggle, RbSQLi, Mendeley, Amazon JP và HTTP theo thứ tự mảng fp. Mảng tp bỏ JP. Chọn MLP 24 và 8 nút, có ES, hệ số 0,8 và ngưỡng 0. Cấu hình này chỉ giảm điểm nên không thể tìm thêm SQLi V13 bỏ sót. Không dùng để tự động chặn.

Chạy scripts/130_train_v16.py rồi scripts/131_evaluate_v16.py sau các bước 118–129. Dữ liệu và trọng số lưu cục bộ. Nguồn [CICIDS2017 bổ sung](https://zenodo.org/records/22730225) mô tả dữ liệu luồng mạng. Chưa xác minh được trường query HTTP phù hợp nên không nhập.
