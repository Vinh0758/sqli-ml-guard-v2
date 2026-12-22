# Char-CNN V6 · Mở rộng lên 177.009 mẫu

**Giữ V5 làm mốc khi ưu tiên giảm bỏ sót.** Trên Mendeley, V6 giảm khoảng 199 cảnh báo nhầm nhưng bỏ sót thêm khoảng 162 mẫu mỗi lần chạy. F1 trung bình chỉ tăng từ 92,23% lên 92,29%. Số bỏ sót trung bình tăng ở cả bảy nhóm. Chưa có cơ sở thay thế V5.

## Kết quả trên 108.004 dòng đánh giá

Mỗi ô dưới đây ghi số báo nhầm / số bỏ sót trên Mendeley (18.588 dòng).

| Seed | V5 | V6 |
|---|---:|---:|
| 42 | 583 / 842 | 418 / 992 |
| 43 | 706 / 706 | 390 / 1.004 |
| 44 | 507 / 928 | 390 / 965 |

Trên Kaggle (375 mẫu), V6 không báo nhầm và bỏ sót lần lượt 1, 2, 2 mẫu, so với 0, 1, 1 ở V5. Trên 89.041 mẫu RbSQLi, cả ba bản V6 đều khớp nhãn nguồn. Tập này cùng nguồn với phần lớn dữ liệu huấn luyện. Trong khảo sát riêng 10.000 tiêu đề ViWiki, số cảnh báo giảm từ 5, 4, 4 xuống 4, 2, 2. Các tiêu đề chưa được xác minh nhãn thủ công.

### Bỏ sót trên Mendeley theo seed 42 / 43 / 44

| Nhóm | Số mẫu dương | V5 | V6 |
|---|---:|---:|---:|
| time_based | 1801 | 69 / 60 / 87 | 83 / 95 / 88 |
| union_based | 1801 | 145 / 103 / 147 | 184 / 172 / 172 |
| error_based | 1165 | 6 / 6 / 14 | 15 / 15 / 12 |
| stacked | 231 | 28 / 21 / 29 | 31 / 28 / 28 |
| boolean | 2935 | 365 / 314 / 414 | 434 / 446 / 427 |
| comment_bypass | 964 | 118 / 103 / 116 | 122 / 127 / 121 |
| other_sqli | 382 | 111 / 99 / 121 | 123 / 121 / 117 |

Boolean có số bỏ sót lớn nhất. Nhóm khác có tỷ lệ bỏ sót cao nhất. Comment bypass vẫn chỉ có 31 mẫu train. Cần kiểm chứng khả năng tổng quát hóa bằng nguồn độc lập đã rà nhãn.

## Cách mở rộng tập train

Từ 65.035 dòng V5, thêm 96.974 dòng RbSQLi chia đều hai lớp và 15.000 tiêu đề ViWiki, tổng cộng 177.009 dòng. Phần tăng thêm có 10.813 cấu trúc mới theo hàm shape của dự án. Mẫu mới đến từ hai nguồn đã biết. Số cấu trúc không tương ứng với số kỹ thuật tấn công độc lập.

Bước 89 kiểm tra mã băm nguồn, dùng seed 42 và khoảng lấy mẫu [0,03; 0,13) liền sau 3% ban đầu, thu 1.030.436 dòng. Bước 90 áp dụng quy tắc chia nhóm cũ, còn 401.647 ứng viên thuộc nhánh train. Loại khóa chuẩn hóa trùng dữ liệu trước, giới hạn 12 dòng bổ sung cho mỗi cấu trúc và cân bằng số dòng RbSQLi hai lớp. Kiểm tra không trùng cấu trúc với RbSQLi đánh giá và không trùng khóa với các tập đã đối chiếu. Phương pháp không đảm bảo phát hiện mọi mẫu tương đồng về nghĩa.

Mỗi bản V6 tiếp tục từ bản V5 mở rộng cùng seed. Dùng AdamW, tốc độ học 0,0002, một lượt qua toàn bộ dữ liệu không lấy mẫu lặp. Giữ từ điển, kiến trúc và ngưỡng 0,5. So sánh này phản ánh cả thay đổi dữ liệu và lịch huấn luyện. Không thể quy toàn bộ khác biệt cho kích thước tập train.

RbSQLi có nhãn theo quy tắc và một phần dữ liệu do AI hỗ trợ. Các nhóm Mendeley và Kaggle được gán bằng quy tắc, mỗi mẫu chỉ nhận một nhóm. Mendeley có cả câu SQL hoàn chỉnh. Tập đánh giá đã được xem ở các vòng trước. Chưa dùng tập frozen. Kết quả chưa chứng minh khả năng bao phủ mọi trường hợp SQLi.

## Tái lập

Từ dữ liệu và trọng số V5, chạy lần lượt trong môi trường dự án.

```powershell
python scripts/89_sample_v6.py
python scripts/90_expand_v6.py
python scripts/91_train_v6.py
python scripts/92_evaluate_v6.py
```

Dữ liệu train ở `data/processed/v6/train.csv`, ba bộ trọng số ở `models/v6/` trên máy huấn luyện. [Chia tập](v6_split.json) · [Huấn luyện](v6_training.json) · [Đánh giá](v6_evaluation.json)
