# V8 · Chọn ngưỡng phát hiện SQLi

**Char-CNN ở ngưỡng 0,15 giảm bỏ sót trên cả bảy nhóm Mendeley so với V7.** Trên 576 yêu cầu HTTP, trung bình phát hiện thêm khoảng 6 yêu cầu dương nhưng phát sinh thêm 38 cảnh báo nhầm. Chưa khuyến nghị chặn tự động. Giữ mô hình hiện hành, chỉ dùng V8 cho nghiên cứu.

## So sánh trung bình ba seed

Mỗi ô ghi số báo nhầm / bỏ sót. Số thập phân do lấy trung bình.

| Nguồn | Số dòng | V6 | V7 | V8 |
|---|---:|---:|---:|---:|
| Kaggle | 375 | 0 / 1,7 | 0 / 2 | 0 / 1 |
| RbSQLi | 89.041 | 0 / 0 | 0 / 0 | 0 / 0 |
| Mendeley | 18.588 | 399,3 / 987 | 254,7 / 1.243 | 412 / 752,7 |
| HTTP | 576 | 43 / 32,7 | 26 / 33,7 | 64 / 27,3 |
| SuperviZ25 | 41.450 | 10.654 / 282,7 | 6.286,3 / 461,7 | 8.778,7 / 286 |

F1 Mendeley lần lượt là 92,29%, 91,47% và 93,61%. Recall trên 773 tham số HTTP dương lần lượt là 91,98%, 89,65% và 93,83%.

### Ảnh hưởng của ngưỡng và mô hình

Trong 138 cấu hình, 105 đạt điều kiện phát triển. Recall trung bình theo nguồn của CNN ở ngưỡng 0,15 là 96,3459%, gần như bằng bản pha 10% LR cùng ngưỡng (96,3447%). Chênh lệch này chưa chứng minh ưu thế thống kê. Chọn trọng số LR bằng 0 theo tiêu chí đã đặt. Các cấu hình pha chỉ được so sánh ở bước phát triển.

| Cấu hình | Recall Mendeley | FPR Mendeley | Recall HTTP | FPR HTTP |
|---|---:|---:|---:|---:|
| LR ngưỡng 0,30 | 45,05% | 3,81% | 52,05% | 0% |
| CNN V8 ngưỡng 0,50 | 87,81% | 2,62% | 55,25% | 6,03% |
| CNN V8 ngưỡng 0,15 | 91,89% | 4,43% | 62,56% | 12,72% |

Giảm ngưỡng đóng góp đáng kể vào mức tăng recall. Chưa thể quy toàn bộ cải thiện cho trọng số nhóm hiếm. Đáng chú ý, trên 773 tham số dương, CNN V8 ở ngưỡng 0,5 đạt 89,65%, bằng V7 sau làm tròn.

### Số bỏ sót trung bình trên Mendeley

| Nhóm | Số dương | V6 | V7 | V8 |
|---|---:|---:|---:|---:|
| Boolean | 2.935 | 435,7 | 575 | 362 |
| Comment bypass | 964 | 123,3 | 149 | 95 |
| Error | 1.165 | 14 | 34,7 | 9,3 |
| Khác | 382 | 120,3 | 144,7 | 109,7 |
| Stacked | 231 | 29 | 39,3 | 24 |
| Time | 1.801 | 88,7 | 120,7 | 72,3 |
| Union | 1.801 | 176 | 179,7 | 80,3 |

Boolean có nhiều lần bỏ sót nhất. Nhóm khác có tỷ lệ bỏ sót cao nhất, khoảng 28,7%. Cần rà lại nhãn và đánh giá riêng trên tham số có nhãn cả hai lớp trước khi chốt ngưỡng cho dịch vụ.

## Huấn luyện và chọn ngưỡng

Dùng đúng 182.727 dòng train của V7. Cả hai nhánh dùng trọng số theo nhóm của bước 83, tăng tần suất các nhóm hiếm và giữ tỷ lệ lớp theo kỳ vọng. Trọng số thực tế của comment_bypass và error_based là 2,984 so với mức 1 cho lớp âm. Nhãn nhóm được gán theo quy tắc và không phải kết luận chuyên gia.

- Char-CNN tiếp tục từ ba checkpoint V7 ứng với seed 42, 43, 44. Mỗi bản lấy 65.035 lượt có hoàn lại, một epoch, AdamW 0,0001. Số lượt này không đồng nghĩa với số dòng khác nhau.
- Logistic Regression học trên toàn bộ tập train, dùng trọng số dòng, đặc trưng ký tự dài 3–4, 131.072 vị trí băm và TF-IDF. Một mô hình dùng chung giữa ba seed. Điểm kết hợp là trung bình có trọng số của hai đầu ra, chưa hiệu chỉnh xác suất.
- Chọn duy nhất một cấu hình trên nhánh phát triển theo khóa nhóm cố định của V3. Thử sáu trọng số LR và 23 ngưỡng. Loại cấu hình nếu có bất kỳ seed nào vượt trần báo nhầm thử nghiệm 1% trên Kaggle, 0,5% trên RbSQLi hoặc 5% trên Mendeley. Trong các cấu hình còn lại, tối đa hóa recall trung bình, mỗi nguồn và seed có trọng số bằng nhau. Nếu hòa, ưu tiên FPR thấp, sau đó trọng số LR thấp và ngưỡng cao. Trần chỉ áp dụng khi chọn trên tập phát triển, không bảo đảm kết quả trên dữ liệu mới.
- Bước 108 kiểm tra mã băm mô hình và dùng quy tắc đã chốt. Kết quả là trung bình ba lần chạy riêng, không bỏ phiếu giữa ba seed. Thống kê theo nhóm đo khả năng phát hiện, không đo độ chính xác khi gọi tên nhóm.

## Giới hạn

Các tập đánh giá đã được xem ở các vòng trước. Chưa sử dụng tập frozen. RbSQLi có nhãn yếu và cùng nguồn với train. Mendeley và SuperviZ25 gồm câu SQL hoàn chỉnh. Trên 576 yêu cầu HTTP, lấy điểm cao nhất sau khi kết hợp ở từng trường, nhãn áp dụng cho cả yêu cầu. 773 tham số HttpParamsDataset chỉ có lớp dương sau lọc, chỉ báo cáo recall. Không gộp các nguồn thành một độ chính xác chung.

## Tái lập

Chuẩn bị dữ liệu và trọng số các bước trước đến V7. Chạy lần lượt từ thư mục dự án.

```powershell
python scripts/106_train_v8.py lr
python scripts/106_train_v8.py cnn
python scripts/107_select_v8.py
python scripts/108_evaluate_v8.py
```

Trọng số cục bộ ở `models/v8/`. [Huấn luyện CNN](v8_training.json) · [Huấn luyện LR](v8_lr.json) · [Chọn cấu hình](v8_selection.json) · [Đánh giá theo nguồn và nhóm](v8_evaluation.json)
