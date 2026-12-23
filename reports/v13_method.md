# V13 — đánh giá mô hình kết hợp điểm có ràng buộc

Ngày 23/12/2026. V13 là ứng viên nghiên cứu, chưa triển khai. Không chấm frozen.

## Cách tái lập

Dùng các tệp cục bộ của V8–V11, gồm bộ nhớ đệm từ script 118. Chạy scripts/121_train_v13.py rồi scripts/122_evaluate_v13.py. Tải thêm hai tệp vào data/raw. Script 122 kiểm tra SHA-256.

- [UIT-ViQuAD2.0](https://huggingface.co/datasets/taidng/UIT-ViQuAD2.0/tree/406f09a45cc106a8f7b7fd0c25078883fe58cb1f/data), train-00000-of-00001.parquet lưu thành viquad.parquet. Chỉ dùng cột question. Chưa xác minh quyền sử dụng thương mại.
- [Banking77 của PolyAI](https://github.com/PolyAI-LDN/task-specific-datasets/tree/master/banking_data), test.csv lưu thành banking77.csv, dùng cột text.

Hai nguồn chỉ dùng khảo sát sau khóa mô hình. Giả định câu hỏi là lành tính theo mục đích bộ dữ liệu, chưa rà tay từng dòng. Lọc trùng group_key với chỉ mục cũ, nguồn bổ sung của script 113, tập HTTP dương phát triển và giữa hai bộ câu hỏi. Còn 28.209/28.454 và 3.079/3.080 câu. Không phát lại yêu cầu hay lưu nội dung trong báo cáo.

## Huấn luyện

Sau V12, dùng lại 54.109 dòng fit của V9. Giữ nguyên các mô hình nền. Học hiệu chỉnh từ trung bình logit ba CNN và logit LR, ràng buộc điểm tăng đơn điệu theo từng đầu vào. Thử 8 mô hình cây tăng cường với 3, 7, 15, 31 lá và hai cách tính trọng số. Thử 8 hệ số dương mỗi mô hình và một đối chứng hệ số 0. Đối chứng dùng trung bình logit rồi chỉnh ngưỡng nên khác V10.

Chọn ngưỡng cao nhất phát hiện ít nhất 87/151 mẫu HTTP dương. Loại nếu quá 13/344 báo nhầm. Trong 17/65 cấu hình đạt yêu cầu, tối đa hóa trung bình balanced accuracy theo nguồn trên 56.017 dòng validation. Chọn 3 lá, trọng số theo dòng, hệ số 0,025. Xem v13_selection.json. Hai lớp HTTP phát triển đến từ hai nguồn khác nhau, có nguy cơ thiên lệch.

## Kết quả sau khóa ngưỡng

| Khảo sát | V10 phát hiện | V13 phát hiện | V10 báo nhầm | V13 báo nhầm |
|---|---:|---:|---:|---:|
| HTTP cũ | 52/73 | 53/73 | 20/503 | 19/503 |
| HTTP Params | 773/773 | 773/773 | — | — |
| ModSec-WP | 5.307/5.308 | 5.307/5.308 | 7/53 | 7/53 |
| UIT-ViQuAD | — | — | 0,67/28.209 | 0/28.209 |
| Banking77 | — | — | 93,67/3.079 | 69/3.079 |
| Mendeley | 8.849,67/9.279 | 8.845/9.279 | 5.240,67/9.309 | 5.070/9.309 |

V10 lấy trung bình ba seed ở mức ưu tiên cao. V13 dùng đồng thời ba CNN. Xem v13_evaluation.json cho toàn bộ nguồn và khoảng tin cậy 95% theo bootstrap 2.000 lần trên nhóm khuôn. Khoảng suy biến khi không quan sát lỗi không chứng minh rủi ro bằng 0. Các tập cũ đã được xem qua nhiều vòng. Mức chênh một yêu cầu HTTP chưa đủ chứng minh cải thiện tổng quát. Mendeley chứa câu SQL đầy đủ nên cần tách khỏi khảo sát đầu vào biểu mẫu. Vẫn còn 20/73 yêu cầu HTTP cũ bị bỏ sót và 7/53 báo nhầm trên ModSec-WP. Chưa nên tự động chặn.
