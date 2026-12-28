# V46 — Bổ sung câu SQL tham chiếu và tham số HTTP bình thường

Ngày 28/12/2026. Giữ V31 làm ứng viên chính. Trong thí nghiệm cấp chuỗi, chỉ bổ sung SQL tham chiếu giảm 2.174–2.232 báo nhầm trên Mendeley nhưng tăng 241–248 lượt bỏ sót ở đó và một lượt trên Kaggle. Thêm OJS chưa cho thấy lợi ích ổn định.

## Kết quả của 12 lượt huấn luyện

Các khoảng thể hiện cực trị của ba seed SGD 42, 7, 2026. Mỗi lượt dùng cùng 65.756 mẫu đánh giá. Tổng lỗi tính báo nhầm và bỏ sót với chi phí bằng nhau.

| Bổ sung so với V45 trọng số 0,25 | Kaggle phát hiện / 160 | Mendeley phát hiện / 16.287 | Mendeley báo nhầm / 17.335 | Tổng lỗi Mendeley |
|---|---:|---:|---:|---:|
| Không thêm | 139 | 8.000–8.016 | 4.123–4.196 | 12.410–12.467 |
| 4.000 SQL | 138 | 7.759–7.768 | 1.949–1.966 | 10.477–10.485 |
| 203 OJS | 139 | 8.004–8.006 | 4.163–4.180 | 12.446–12.461 |
| Cả hai | 138 | 7.754–7.760 | 1.941–1.961 | 10.474–10.488 |

Ở seed 42, khi chỉ thêm SQL, số báo nhầm ở 10.780 mẫu Normal có khóa bắt đầu bằng từ SELECT giảm từ 4.081 xuống 1.954. Trên 6.555 mẫu còn lại, số báo nhầm giảm từ 115 xuống 10. Đây là phân nhóm theo văn bản, chưa xác nhận câu SQL hợp lệ.

Mọi cấu hình có 0 cảnh báo trên 599 mẫu thường Kaggle, 28.209 câu UIT-ViQuAD và 87 giá trị OJS kiểm tra, cùng 1 cảnh báo trên 3.079 câu Banking77. Phần OJS chỉ có nhãn thường, không đo được khả năng phát hiện tấn công. Mốc đã có 0 báo nhầm ở đây.

## Phương pháp và giới hạn

Chạy sau [V36](v36_method.md) và [V45](v45_method.md) bằng lệnh `.venv\Scripts\python.exe scripts/204_normal_v46.py`. Dùng dữ liệu cục bộ, gồm cả [SQL Create Context](source_inventory.md) và [MicroData validation](micro_validation.md). Script đối chiếu mã băm và số đếm mốc V45 từng seed. Xem [kết quả từng lượt](v46_results.json).

- Giữ 182.727 mẫu V7, 9.561 mẫu nhãn dương tạm trọng số 0,25. Mẫu bổ sung nhận nhãn 0, trọng số 1. Dùng đặc trưng và cấu hình SGD của V45. Việc đổi kích thước và thứ tự tập học cũng có thể ảnh hưởng kết quả.
- Khảo sát tệp train đầu tiên và hai tệp validation MicroData. Sau khi loại khóa trùng dữ liệu nền, các tập đánh giá và validation, không còn mẫu train phù hợp. Không dùng 5 khóa validation còn lại để chấm điểm.
- Tái tạo phép chia OJS V36, kiểm tra chỉ mục 203 nhóm học và 87 nhóm kiểm tra. Giữ khóa kiểm tra riêng. Chỉ lấy giá trị tham số của yêu cầu có cả hai nhãn normal.
- Lấy trường answer bắt đầu bằng từ SELECT, tối đa 1.000 ký tự, chọn 4.000 khóa khác nhau với seed 42 sau khi loại khóa đã dùng. Coi đây là câu tham chiếu bình thường theo mục đích của nguồn. Không thực thi SQL, không gửi yêu cầu HTTP.

Khóa chuẩn hóa che chữ số không loại hết trùng khuôn. Các nguồn đã được khảo sát, chưa mở frozen. Mendeley có nhiều câu SQL hoàn chỉnh, khác dữ liệu API thực tế. Chưa thể suy rộng mức giảm báo nhầm sang môi trường triển khai. Bước tiếp theo là kiểm tra mức bổ sung SQL thấp hơn với ràng buộc về số mẫu SQLi phát hiện được.
