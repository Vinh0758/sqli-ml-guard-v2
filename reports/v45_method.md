# V45 — Trọng số dữ liệu nhãn tạm và báo nhầm theo nhóm

Ngày 28/12/2026. Giữ V31 làm ứng viên chính. V45 khảo sát mô hình văn bản của V43, chưa so sánh trực tiếp với V31. Chưa có mức trọng số bổ sung nào giảm tổng số lỗi Mendeley so với đối chứng ở bất kỳ seed nào.

## Kết quả

Mỗi khoảng là giá trị nhỏ nhất và lớn nhất qua ba seed SGD. Tổng lỗi tính mỗi lần bỏ sót và mỗi báo nhầm là một lỗi. Các nguồn được báo cáo riêng.

| Trọng số 9.561 mẫu nhãn tạm | Kaggle phát hiện / 160 | Mendeley phát hiện / 16.287 | Mendeley báo nhầm / 17.335 | Tổng lỗi Mendeley |
|---|---:|---:|---:|---:|
| Không bổ sung | 122 | 7.274–7.282 | 2.837–2.859 | 11.850–11.864 |
| 0,05 | 131 | 7.627–7.645 | 3.463–3.541 | 12.123–12.183 |
| 0,10 | 135 | 7.772–7.783 | 3.744–3.814 | 12.259–12.318 |
| 0,25 | 139 | 8.000–8.016 | 4.123–4.196 | 12.410–12.467 |
| 0,50 (V43) | 140 | 8.260–8.286 | 4.454–4.556 | 12.481–12.557 |

Không ghi nhận cảnh báo trên 599 mẫu thường Kaggle và 28.209 câu UIT-ViQuAD. Trên 3.079 câu Banking77, đối chứng có 0 cảnh báo và các cấu hình bổ sung đều có 1. Hai tập văn bản được giả định lành tính.

## Báo nhầm tập trung ở đâu?

Trong các mẫu Mendeley nhãn Normal sau lọc, 10.780 khóa chuẩn hóa bắt đầu bằng từ SELECT và 6.555 khóa còn lại không có đặc điểm này. Số đếm theo khóa chuẩn hóa có thể khác số đếm theo chuỗi gốc. Tiền tố chỉ dùng để phân tích, không xác nhận cú pháp hoặc độ an toàn.

| Seed | Báo nhầm nhóm SELECT, đối chứng → 0,50 | Nhóm còn lại | Tỷ trọng nhóm SELECT trong mức tăng ròng |
|---|---:|---:|---:|
| 42 | 2.794 → 4.438 | 65 → 118 | 96,9% |
| 7 | 2.786 → 4.437 | 65 → 118 | 96,9% |
| 2026 | 2.773 → 4.338 | 64 → 116 | 96,8% |

Giảm trọng số từ 0,50 xuống 0,25 giúp giảm 331–360 báo nhầm Mendeley nhưng bỏ sót thêm 260–270 mẫu Mendeley và một mẫu Kaggle. Không thể suy ra riêng từ SELECT gây lỗi. Với dữ liệu API cần đánh giá thêm trên đầu vào hợp lệ cùng miền, giữ riêng một nguồn chưa dùng để chọn cấu hình. Không miễn cảnh báo theo tiền tố.

## Tái lập

Chạy `.venv\Scripts\python.exe scripts/203_weights_v45.py` sau [V44](v44_method.md). Dùng chung bước chuẩn bị V44, kiểm tra mã băm đầu vào và đối chiếu cả bốn ô ma trận nhầm lẫn của hai cấu hình mốc trên bốn nguồn ở từng seed. Giữ phép chia seed 42, thay seed SGD giữa 42, 7 và 2026. Mỗi lượt chấm cùng 65.669 mẫu. Không cộng các lần chạy thành số mẫu độc lập.

[Số đếm chi tiết](v45_results.json). Nhãn nguồn bổ sung chưa được xác minh. Đây là đánh giá phát triển, chưa dùng tập frozen, chưa lưu trọng số mới hay thay đổi dịch vụ.
