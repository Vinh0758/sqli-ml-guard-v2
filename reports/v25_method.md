# V25 — hiệu chỉnh theo vai trò trường HTTP

Ngày 23/12/2026. Chỉ thử ngoại tuyến. Giữ V13, không áp dụng giảm điểm theo tên trường vào dịch vụ. Chưa chấm frozen.

## Dữ liệu và giới hạn

Tải train-00000-of-00001.parquet của [dataset-v2](https://huggingface.co/datasets/vyykaaa/dataset-v2/tree/ebbc27a3494305b56959e0e57ad69e73806c4658/data) thành data/raw/vyy_train.parquet. Trong 300.168 dòng có 169.178 dòng đủ nhãn, gồm 57.398 SQLi và 111.780 bình thường. Bỏ 98.319 ngoài phạm vi, 67.074 trùng giá trị đã biết, gộp 420 bản lặp. Còn 3.365 yêu cầu SQLi thuộc 2.821 khuôn, không còn mẫu âm. Chỉ khảo sát recall. Khóa train trong v25_inventory.json chỉ phân vùng gốc, không dùng để học. Nguồn cùng họ với tập test dataset-v2.

Bộ đọc chỉ gắn vai trò khi bật with_context. Không xuất tên trường hay nội dung đầu vào. Phân biệt query và JSON, nhận diện nhóm tìm kiếm, mã định danh, phân trang, sắp xếp, văn bản, tài khoản và liên kết. Đây là suy đoán từ tên trường, không phải lược đồ do ứng dụng xác nhận. Chỉ số địa điểm query/JSON không dùng để học vì tập phát triển không có giá trị JSON. Đối chiếu lại số đếm V13 với V24.

## Lựa chọn

Giữ trọng số V13. Học độ dịch điểm theo vai trò bằng mất mát logistic với phạt L2, trọng số nghịch đảo số lần lặp khuôn trong vai trò và giới hạn độ dịch từ -1 đến 1. Chỉ học trên yêu cầu có đúng một giá trị. Mỗi vai trò cần ít nhất ba khuôn mỗi lớp. Chỉ tìm kiếm đạt yêu cầu với 310 âm và 150 dương. Các vai trò khác giữ nguyên điểm. Gộp yêu cầu bằng điểm cao nhất sau điều chỉnh.

Thử năm mức phạt với năm phần chia theo khuôn trên 495 yêu cầu phát triển cũ. Tối đa hóa phát hiện với tối đa 13 báo nhầm rồi ưu tiên mất mát nhỏ hơn. Mức phạt 32 đạt 84/151 dương và 10/344 báo nhầm khi gộp dự đoán ngoài từng phần. V13 đạt 87 và 13. Học lại trên tập phát triển cho độ dịch -0,127945. Hai lớp phát triển đến từ hai nguồn khác nhau. Không thể tách hoàn toàn ảnh hưởng của nguồn và vai trò.

## Khảo sát sau khóa cấu hình

| Nguồn | Yêu cầu có trường tìm kiếm | SQLi V13 → V25 | Báo nhầm V13 → V25 |
|---|---:|---:|---:|
| HTTP cũ | 451/576 | 53 → 52 / 73 | 19 → 15 / 503 |
| ECML | 0/3.457 | 264 → 264 / 292 | 368 → 368 / 3.165 |
| dataset-v2 test | 105/167 | 110 → 109 / 112 | 0 → 0 / 55 |
| dataset-web-attack | 3/6 | 4 → 4 / 6 | thiếu âm |
| llm-dataset | 11/75 | 6 → 6 / 6 | 17 → 17 / 69 |
| ModSec-WP | 2/5.361 | 5.307 → 5.307 / 5.308 | 7 → 7 / 53 |
| MicroData validation | 20/21 | 14 → 14 / 21 | thiếu âm |
| WAMM | 134/505 | 325 → 324 / 392 | 11 → 10 / 113 |
| dataset-v2 bổ sung | 3.334/3.365 | 3.244 → 3.207 / 3.365 | thiếu âm |

Đối chứng dịch cùng mức cho mọi trường đạt 52 phát hiện và 12 báo nhầm trên HTTP cũ, nhưng mất 13 phát hiện WAMM so với V13. V25 chưa chứng minh lợi ích ổn định. Tên trường có thể do người gửi lựa chọn. Không dùng riêng tên trường để giảm mức bảo vệ. Các khảo sát cũ đã được xem nhiều lần. Xem v25_http.json để tra đối chứng và khoảng tin cậy 95% theo 2.000 lượt bootstrap nhóm khuôn.

## Tái lập

Sau V24, dùng Python trong .venv chạy lần lượt scripts/156_context_v25.py, scripts/157_dev_v25.py, scripts/158_train_v25.py và scripts/159_evaluate_v25.py. Tham số học được lưu trong reports/v25_selection.json. Dữ liệu gốc và bộ nhớ đệm điểm chỉ lưu cục bộ.
