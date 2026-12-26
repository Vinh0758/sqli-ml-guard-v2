# V42 – Random Forest ở tầng kết hợp

Ngày 26/12/2026. Giữ V31 làm ứng viên chính. V42 phát hiện thêm 31 mẫu SQLi nhưng báo nhầm thêm 73 yêu cầu trên tám nguồn. Riêng HTTP phát hiện thêm 2 và báo nhầm thêm 11. ECML phát hiện thêm 4 và báo nhầm thêm 66.

## Thiết kế

Chạy `python scripts/199_train_v42.py` sau khi tạo bộ đặc trưng V31 bằng script 173. Dùng lại sáu điểm đầu vào, 495 mẫu phát triển chia năm phần theo nhóm và 64 mẫu thường đại diện từ CLINC với trọng số 1. Thay Extra Trees bằng Random Forest với 256 cây, tối thiểu 5 mẫu mỗi lá, seed 42. Giữ ngân sách hai báo nhầm của V31. Chọn ngưỡng lớn hơn giữa hai ngưỡng từ dự đoán ngoài phần huấn luyện và dự đoán sau khi khớp lại toàn bộ tập phát triển. Cả hai phiên bản đều phát hiện 109 mẫu và báo nhầm 2 trên dự đoán ngoài phần huấn luyện.

[Thông số đã lưu](v42_training.json) được ghi trước khi đọc tám nguồn khảo sát. Mã kiểm tra lại mã băm mô hình V31, số nhóm, ma trận nhầm lẫn và kết quả trung bình V31 so với V40. Các nguồn đã dùng qua nhiều vòng nghiên cứu. Chưa chấm kiểm định cuối.

## Trung bình trên sáu nguồn có đủ hai lớp

Mỗi nguồn có trọng số bằng nhau. Hai cột mô hình tính bằng phần trăm, chênh lệch tính bằng điểm phần trăm. Ngoặc vuông ghi khoảng tin cậy 95% từ 5.000 lần lấy mẫu lại ghép cặp theo nhóm, seed 42. Chỉ giữ lượt tính được chỉ số tương ứng.

| Chỉ số | V31 | V42 | V42 trừ V31 |
|---|---:|---:|---:|
| Precision | 78,61 [73,76 đến 88,83] | 79,49 [73,46 đến 86,32] | +0,88 [−3,92 đến 3,10] |
| Recall | 91,68 [88,79 đến 94,49] | 92,71 [89,92 đến 95,35] | +1,03 [0,41 đến 1,76] |
| F1 | 81,93 [75,89 đến 89,82] | 83,93 [78,03 đến 88,73] | +2,00 [−2,17 đến 4,18] |
| Tỷ lệ báo nhầm | 4,07 [1,85 đến 4,72] | 3,94 [2,68 đến 5,29] | −0,13 [−1,27 đến 1,60] |

## Vì sao số báo nhầm tăng trong khi tỷ lệ trung bình giảm?

LLM19 chỉ có 69 mẫu thường, số báo nhầm giảm từ 10 xuống 4. ECML có 3.165 mẫu thường, số báo nhầm tăng từ 213 lên 279. Hai nguồn có cùng trọng số trong trung bình dù quy mô khác nhau. Khi đếm trực tiếp trên 3.958 yêu cầu thường, số báo nhầm tăng từ 239 lên 312. Trong 6.210 yêu cầu SQLi, số bỏ sót giảm từ 225 xuống 194.

Khoảng tin cậy của chênh lệch F1 chứa 0. Khi tính lại trung bình năm nguồn sau khi bỏ LLM19, chênh lệch F1 đổi dấu. Vì vậy, chưa có bằng chứng đủ ổn định để thay V31. Xem [số liệu từng nguồn và số lượt hợp lệ](v42_results.json).
