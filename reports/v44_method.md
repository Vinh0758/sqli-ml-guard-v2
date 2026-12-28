# V44 — Kiểm tra tác động của nhãn tạm trong V43

Ngày 28/12/2026. Giữ V31 làm ứng viên chính. Cả ba lần chạy đều cho thấy thêm dữ liệu giúp giảm bỏ sót trên Kaggle nhưng làm tăng tổng lỗi trên Mendeley. Chưa dùng V43 để thay thế mô hình hiện hành.

## Kết quả trên 65.669 chuỗi mỗi lượt

Mỗi ô ghi số mẫu của đối chứng → V43. Chỉ số theo nhãn nguồn. Hai tập văn bản thông thường được giả định là lành tính.

| Seed SGD | Kaggle phát hiện / 160 | Mendeley phát hiện / 16.287 | Mendeley báo nhầm / 17.335 | Tổng lỗi tăng trên Mendeley |
|---|---:|---:|---:|---:|
| 42 | 122 → 140 | 7.282 → 8.286 | 2.859 → 4.556 | 693 |
| 7 | 122 → 140 | 7.280 → 8.285 | 2.851 → 4.555 | 699 |
| 2026 | 122 → 140 | 7.274 → 8.260 | 2.837 → 4.454 | 631 |

Ở cả ba seed, hai cấu hình đều không cảnh báo trên 599 mẫu thường Kaggle và 28.209 câu hỏi UIT-ViQuAD. Trên 3.079 câu Banking77, số cảnh báo tăng từ 0 lên 1. Với seed 42 trên Mendeley, V43 sửa đúng 1.016 dự đoán và làm sai 1.709 dự đoán trước đó đúng.

## Tái lập và giới hạn

Chạy `.venv\Scripts\python.exe scripts/202_validate_v44.py` từ thư mục dự án sau [V43](v43_method.md), dùng thêm hai tệp của [V13](v13_method.md). Xem [số đếm và mã băm](v44_results.json). Script huấn luyện lại sáu lần, kiểm tra kết quả Kaggle seed 42 và chỉ xuất số liệu tổng hợp.

Giữ cách chia V43 với seed 42, thay seed SGD. Đối chứng dùng 182.727 mẫu V7. V43 bổ sung 9.561 chuỗi nhãn dương tạm với trọng số 0,5. Chưa xác minh nguồn và nhãn. Chênh lệch phản ánh cả thay đổi kích thước tập học và thứ tự cập nhật.

Giữ nguyên Kaggle validation. Lần lượt lọc Mendeley, UIT-ViQuAD và Banking77 theo khóa chuẩn hóa che chữ số. Loại khóa rỗng, trùng tập huấn luyện, tập giữ lại V43 hoặc tập đánh giá đã lấy trước đó. Loại nhóm nhãn mâu thuẫn và giữ một mẫu mỗi khóa. Vẫn có thể trùng cấu trúc rộng hơn. Các nguồn từng được khảo sát và Mendeley tham gia lọc cấu trúc V43. Đây là đánh giá phát triển, chưa chấm frozen.

Mendeley chứa nhiều câu SQL hợp lệ khác với đầu vào API. Không dùng tỷ lệ lỗi này để dự báo trực tiếp lưu lượng web. Ưu tiên tiếp theo là tách câu SQL hoàn chỉnh khỏi văn bản thông thường trong phân tích lỗi và kiểm tra nhãn trước khi thay đổi trọng số.
