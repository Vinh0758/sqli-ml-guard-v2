# V22 — cân bằng nguồn và học từ V13

Ngày 23/12/2026. Giữ V13 làm mốc nghiên cứu. Chưa triển khai hoặc chấm frozen.

## Thiết kế

Khởi tạo từ V21 epoch 3. Tinh chỉnh hai epoch trên cùng 41.981 dòng đã thuộc train V7, seed 42, giới hạn 12.000 mỗi cặp nguồn và nhãn. Gồm 24.000 RbSQLi, 12.000 ViWiki, 3.035 Kaggle và 2.946 SQLIA. Không tính đây là dữ liệu mới. Mọi nhánh dùng AdamW, tốc độ học 0,0004, batch 512. Cân bằng bằng cách đặt tổng trọng số từng nguồn bằng nhau. Nhánh học từ V13 kết hợp BCE nhãn gốc và BCE mềm với trọng số 1/2 mỗi phần, nhân phần mềm với bình phương nhiệt độ 2. Dùng khoảng cách điểm đến ngưỡng V13 làm logit giáo viên. Đây là tín hiệu trong mẫu chưa hiệu chuẩn vì V13 đã học từ tập nền này.

Chọn theo số dương phát hiện trong 151 dương phát triển với tối đa 13 báo nhầm trong 344 âm, rồi ưu tiên ít báo nhầm và epoch sớm. Hai lớp HTTP phát triển khác nguồn. Khóa lựa chọn trước khi chấm khảo sát.

| Nhánh | Epoch | Dương phát hiện | Báo nhầm |
|---|---:|---:|---:|
| Chỉ nhãn | 1 | 58 | 13 |
| Cân bằng nguồn | 1 | 63 | 13 |
| Học từ V13 | 2 | 70 | 13 |
| Cả hai, chọn làm V22 | 1 | 77 | 13 |

## Khảo sát theo nguồn

| Nguồn | SQLi V13 | SQLi V21 | SQLi V22 | Báo nhầm V13 / V21 / V22 | Mẫu âm |
|---|---:|---:|---:|---:|---:|
| HTTP cũ | 53/73 | 40/73 | 43/73 | 19 / 20 / 22 | 503 |
| ECML | 264/292 | 216/292 | 211/292 | 368 / 174 / 158 | 3.165 |
| dataset-v2 | 110/112 | 98/112 | 102/112 | 0 / 0 / 0 | 55 |
| dataset-web-attack | 4/6 | 1/6 | 1/6 | — | 0 |
| llm-dataset | 6/6 | 6/6 | 6/6 | 17 / 6 / 12 | 69 |
| ModSec-WP | 5.307/5.308 | 4.185/5.308 | 4.688/5.308 | 7 / 0 / 0 | 53 |
| MicroData validation | 14/21 | 14/21 | 14/21 | — | 0 |
| WAMM | 325/392 | 265/392 | 276/392 | 11 / 0 / 0 | 113 |

Trên WAMM, V22 tìm được 14 mẫu V13 bỏ sót nhưng mất 63 phát hiện của V13. Cả 392 dương đều có giá trị dài nhất không quá 128 byte. Trên ModSec-WP, 519 trong 619 phát hiện bị mất cũng ở nhóm này. Chỉ mở rộng cửa sổ đầu vào khó giải quyết nguyên nhân. Ghép toàn bộ cảnh báo V22 với V13 trên ECML sẽ thêm 2 dương và 120 báo nhầm. Không đề xuất ghép tự động.

Cân bằng nguồn không cải thiện nhất quán. Nhánh chỉ học từ V13 đạt 4.854 phát hiện ModSec-WP và 282 WAMM, cao hơn nhánh kết hợp. Giữ quyết định đã khóa. Chỉ một seed, các khảo sát cũ đã được xem nhiều lần. Xem v22_http.json, khóa both là V22, khoảng tin cậy 95% dùng bootstrap 2.000 lần theo khuôn. Không suy diễn tỷ lệ báo nhầm bằng 0 trong thực tế.

## Nguồn WAMM và tái lập

[CyShield Security R&D, WAMM DS-Base](https://github.com/CyShield-Security-R-D/WAMM-Dataset-Repository/tree/2783eab560c4355f5976a57fc2e97a2e6c5c79a1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Tải DS-Base.zip thành data/raw/wamm_base.zip. Bộ này dựa trên SR-BH 2020, có xử lý nhãn bằng AI. Tệp thực chứa 859.293 dòng, cột Full_request và class, khác mô tả README. Chưa xác minh độc lập nguồn gốc từng nhãn.

Chỉ xét 249.100 SQL Injection và 476.674 Normal. Loại 660.349 dòng không có giá trị query hoặc JSON hợp lệ trong giới hạn hiện tại, 64.374 dòng trùng khóa cũ, 526 bản lặp và 20 nhóm mâu thuẫn. Giữ 505 nhóm yêu cầu để khảo sát. Nhãn giao dịch có thể phản ánh thành phần khác. Không phát lại yêu cầu hay xuất nội dung gốc.

Sau V21, chạy lần lượt scripts/145_teacher_v22.py, 146_train_v22.py, 147_select_v22.py và 149_evaluate_v22.py. Bước 149 gọi bộ lọc 148. Điểm giáo viên và trọng số lưu cục bộ.

## Tốc độ

Đo tuần tự trên 576 yêu cầu HTTP cũ, hai luồng CPU, làm nóng 20 lần, xoay thứ tự mô hình. Trung vị V13, V21, V22 lần lượt 7,21, 1,67, 1,62 ms. P95 tương ứng 13,62, 3,03, 3,08 ms. V22 đạt khoảng 526 yêu cầu/giây và tệp trọng số 56.653 byte. Không tính mạng, tải tệp hay phân tích HTTP. V21 và V22 cùng kiến trúc, chênh lệch nhỏ trong một lần đo chưa đủ kết luận mô hình nào nhanh hơn.
