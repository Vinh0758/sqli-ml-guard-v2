# V26 — xử lý bất đồng và kiểm tra độ tin cậy

Ngày 23/12/2026. Giữ V13 làm mốc nghiên cứu. Chưa triển khai hoặc chấm frozen.

## Thiết kế

Script 160 lấy điểm lớn nhất theo yêu cầu của V13, hai SVM V18 (char, char_wb ngưỡng thấp), V22 và V23 sau khi trừ ngưỡng từng mô hình. Kiểm tra khớp nhóm, nhãn, chỉ số trường và điểm V13 với bước 156–157. Các mô hình cùng sử dụng dữ liệu nền, không thể coi năm phiếu là năm bằng chứng độc lập.

Học hồi quy logistic có hệ số không âm trên 495 yêu cầu phát triển, chia năm phần theo khuôn với 337 nhóm. Chuẩn hóa trong từng phần huấn luyện. So sánh năm mức phạt theo Brier ngoài từng phần chia. Chọn 0,1. Hệ số điểm V13 và V23 bằng 0 trong hồi quy nhưng cả hai vẫn tham gia xác định bất đồng. Khi đồng thuận giữ kết luận chung, khi bất đồng dùng ngưỡng 0,35756 để tối đa hóa phát hiện với tối đa 13 báo nhầm trên dự đoán ngoài từng phần chia. Kết quả 94/151 dương và 11/344 báo nhầm. Sau khi học lại trên toàn bộ tập phát triển, kết quả trong mẫu là 92 và 8. Các mô hình nền, mức phạt và ngưỡng đã dùng thông tin phát triển, không coi đây là kiểm thử cuối.

## Kết quả theo yêu cầu

Mỗi ô ghi phát hiện SQLi / báo nhầm. Dấu gạch ngang chỉ nguồn thiếu âm. Cột cuối cộng V13 và các yêu cầu được đề nghị rà soát, không phải dự đoán đã xác minh.

| Nguồn | V13 | V26 quyết định khi bất đồng | V13 kèm rà soát |
|---|---:|---:|---:|
| HTTP cũ | 53 / 19 | 58 / 22 | 55 / 19 |
| ECML | 264 / 368 | 267 / 441 | 264 / 372 |
| dataset-v2 test | 110 / 0 | 111 / 0 | 112 / 0 |
| dataset-web-attack | 4 / — | 3 / — | 4 / — |
| llm-dataset | 6 / 17 | 6 / 25 | 6 / 17 |
| ModSec-WP | 5.307 / 7 | 5.268 / 4 | 5.307 / 7 |
| MicroData validation | 14 / — | 15 / — | 14 / — |
| WAMM | 325 / 11 | 321 / 4 | 336 / 11 |
| dataset-v2 bổ sung | 3.244 / — | 3.330 / — | 3.282 / — |

Sau khi thấy ECML tăng 73 báo nhầm, thử phương án bổ sung giữ nguyên mọi cảnh báo V13. Chỉ đưa vào hàng rà soát các yêu cầu âm theo V13 có bất đồng và điểm V26 đạt 0,9 hoặc cao hơn mọi điểm âm tương ứng trên tập phát triển, lấy ngưỡng chặt hơn. Ngưỡng thực tế 0,9, thêm một dương và không thêm báo nhầm trên tập phát triển. Kết quả mang tính thăm dò vì đã xem các nguồn khảo sát. Chưa dùng để chặn.

## Độ tin cậy

So sánh điểm xác suất V26 trước quy tắc đồng thuận với hồi quy logistic một biến trên điểm V13, giữ nguyên quyết định gốc V13. Brier là trung bình bình phương sai số xác suất. ECE dùng 10 khoảng xác suất đều nhau, tính trung bình có trọng số của chênh lệch tuyệt đối giữa xác suất dự đoán và tỷ lệ dương quan sát. Giá trị thấp hơn tốt hơn. Chỉ báo hiệu chuẩn trên nguồn có cả hai lớp.

| Nguồn | Brier V13 → V26 | ECE V13 → V26 |
|---|---:|---:|
| Phát triển ngoài từng phần chia | 0,1320 → 0,1183 | 0,0815 → 0,0315 |
| HTTP cũ | 0,0705 → 0,0667 | 0,1590 → 0,1284 |
| ECML | 0,0833 → 0,1260 | 0,2368 → 0,2709 |
| WAMM | 0,1319 → 0,1102 | 0,1487 → 0,1011 |

Trên WAMM có 51 dự đoán sai dù năm mô hình đồng thuận. Trên ECML có 45 lỗi trong 469 quyết định V26 có điểm hỗ trợ lớp dự đoán từ 0,9. Không diễn giải điểm thành xác suất chính xác cho mọi nguồn. Hai lớp phát triển đến từ hai nguồn khác nhau. Xem v26_http.json và v26_review.json cho thống kê bất đồng, phân bố điểm và khoảng tin cậy 95% của recall, báo nhầm, accuracy theo 2.000 lượt bootstrap khuôn.

## Tái lập

Sau V25 chạy scripts/160_scores_v26.py, scripts/161_train_v26.py, scripts/162_evaluate_v26.py và scripts/163_review_v26.py trong .venv. Hệ số và ngưỡng nằm trong v26_selection.json, điểm từng yêu cầu chỉ lưu cục bộ.
