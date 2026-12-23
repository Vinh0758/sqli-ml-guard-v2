# V21 — CNN và Transformer trên 256 byte

Ngày 23/12/2026. Giữ V13 làm mốc nghiên cứu. Chưa triển khai hoặc chấm frozen.

## Huấn luyện

Cùng 182.727 mẫu, seed 42, AdamW và lịch học bốn epoch như V20. Mã hóa UTF-8, giữ 128 byte đầu và 128 byte cuối nếu vượt giới hạn. V20 đã dùng tích chập để tạo token. V21 thêm lớp tích chập với kết nối tắt, giữ đặc trưng cực đại cục bộ song song với trung bình và cực đại từ Transformer. Gộp bốn vị trí CNN trước khối attention. Mô hình có 12.589 tham số. Bốn vòng học trên CPU bốn luồng mất tổng cộng khoảng 327 giây.

Chọn điểm lớn nhất giữa các trường trong yêu cầu. Chọn ngưỡng theo số SQLi phát hiện tối đa trong 151 dương và giới hạn 13 báo nhầm trong 344 âm phát triển. Ưu tiên ít báo nhầm rồi epoch sớm khi hòa. Epoch 3 thắng với 65 phát hiện và 13 báo nhầm, so với 32 và 10 của V20, 87 và 13 của V13. Hai lớp phát triển lấy từ hai nguồn khác nhau.

## Khảo sát sau khi khóa ngưỡng

| Nguồn | SQLi V13 | SQLi V20 | SQLi V21 | Báo nhầm V13 / V20 / V21 | Số mẫu âm |
|---|---:|---:|---:|---:|---:|
| HTTP cũ | 53/73 | 14/73 | 40/73 | 19 / 20 / 20 | 503 |
| ECML | 264/292 | 182/292 | 216/292 | 368 / 104 / 174 | 3.165 |
| dataset-v2 | 110/112 | 67/112 | 98/112 | 0 / 0 / 0 | 55 |
| dataset-web-attack | 4/6 | 2/6 | 1/6 | — | 0 |
| llm-dataset | 6/6 | 4/6 | 6/6 | 17 / 0 / 6 | 69 |
| ModSec-WP | 5.307/5.308 | 4.387/5.308 | 4.185/5.308 | 7 / 0 / 0 | 53 |
| MicroData validation | 14/21 | 3/21 | 14/21 | — | 0 |

Trên ModSec-WP, V21 mất 778 phát hiện so với V13 ngay cả ở nhóm có giá trị dài nhất không quá 128 byte. Nhóm 129–256 byte có 1.958 mẫu SQLi. V21 đọc đủ nhưng chỉ phát hiện 1.696, thấp hơn 1.820 của V20. Trên HTTP cũ cùng nhóm độ dài, V21 tăng từ 5 lên 10 trên 14 dương so với V20. Kiến trúc, ngưỡng và giới hạn đầu vào đều thay đổi nên chưa tách được tác động của riêng độ dài. Chỉ huấn luyện một seed. Các nguồn đã khảo sát nhiều vòng. Xem v21_http.json cho số liệu theo nhóm và khoảng tin cậy 95% bootstrap theo khuôn với 2.000 lượt.

## Đo cùng lần chạy trên CPU

| Mô hình | Tệp trọng số (byte) | Trung vị (ms) | P95 (ms) | Yêu cầu/giây |
|---|---:|---:|---:|---:|
| V13 | 2.374.495 | 8,38 | 14,39 | 110,8 |
| V20 | 48.917 | 1,36 | 2,38 | 686,5 |
| V21 | 56.653 | 1,97 | 3,36 | 480,9 |

Đo tuần tự 576 yêu cầu HTTP cũ trên CPU hai luồng sau 20 lượt làm nóng mỗi mô hình, xoay thứ tự theo yêu cầu. Tính cả mã hóa và gộp trường. Không tính phân tích HTTP, mạng hoặc tải tệp. Dung lượng tệp không phản ánh RAM. Các số tốc độ V13 và V20 được đo lại trong cùng phiên với V21.

## Tái lập

Sau bước 137 và 140–142, chạy scripts/143_train_v21.py rồi scripts/144_evaluate_v21.py bằng Python trong .venv. Kiểm tra mã băm checkpoint, thứ tự nhãn, nhóm, vị trí trường và số đếm V13/V20 theo báo cáo cũ. Trọng số chỉ lưu cục bộ.
