# Char-CNN V5 · Đánh giá mở rộng dữ liệu

Trên 18.588 dòng Mendeley, F1 trung bình tăng từ 90,22% ở nhánh đối chứng lên 92,23% ở V5. Độ lệch chuẩn mẫu lần lượt là 0,65 và 0,15 điểm phần trăm. Số cảnh báo nhầm trung bình giảm từ 938,3 xuống 598,7 và số bỏ sót giảm từ 881,7 xuống 825,3. Với seed 44, V5 bỏ sót nhiều hơn đối chứng 108 dòng. Không chọn seed theo điểm đánh giá.

| Seed | Đối chứng báo nhầm | V5 báo nhầm | Đối chứng bỏ sót | V5 bỏ sót |
|---|---:|---:|---:|---:|
| 42 | 991 | 583 | 959 | 842 |
| 43 | 844 | 706 | 866 | 706 |
| 44 | 980 | 507 | 820 | 928 |

Trên Kaggle (375 dòng), V5 bỏ sót lần lượt 0, 1, 1 mẫu và đối chứng không bỏ sót. Cả hai không báo nhầm. Trên RbSQLi (89.041 dòng), số báo nhầm lần lượt là 0, 4, 0 ở V5 và 0, 0, 2 ở đối chứng. Cả hai không bỏ sót theo nhãn nguồn.

Trên 10.000 tiêu đề ViWiki lấy từ phần khảo sát cũ, V5 cảnh báo 5, 4, 4 lần, đối chứng 6, 7, 8 lần, V4 cảnh báo 7 lần. Đây là số cảnh báo trên văn bản chưa rà nhãn thủ công. Tiêu đề không đại diện cho mọi đầu vào tiếng Việt.

## Số mẫu dương bị bỏ sót trên Mendeley

Các cột ghi theo thứ tự seed 42 / 43 / 44. Phép đo xét khả năng phát hiện, không yêu cầu gọi đúng tên nhóm.

| Nhóm | Mẫu dương | Đối chứng | V5 |
|---|---:|---:|---:|
| time_based | 1801 | 90 / 76 / 73 | 69 / 60 / 87 |
| union_based | 1801 | 186 / 154 / 123 | 145 / 103 / 147 |
| error_based | 1165 | 12 / 7 / 8 | 6 / 6 / 14 |
| stacked | 231 | 22 / 21 / 21 | 28 / 21 / 29 |
| boolean | 2935 | 415 / 393 / 379 | 365 / 314 / 414 |
| comment_bypass | 964 | 124 / 108 / 112 | 118 / 103 / 116 |
| other_sqli | 382 | 110 / 107 / 104 | 111 / 99 / 121 |

Boolean có số bỏ sót lớn nhất. Nhóm khác và stacked có số bỏ sót trung bình cao hơn đối chứng. Cần ưu tiên rà nhãn các nhóm này, bổ sung ví dụ độc lập cho comment_bypass và kiểm chứng trên dữ liệu mới trước khi triển khai.

## Dữ liệu và đối chứng

Tập train tăng từ 19.035 lên 65.035 dòng. Phần bổ sung gồm 20.000 dòng RbSQLi nhãn dương, 20.000 dòng RbSQLi nhãn âm và 6.000 tiêu đề ViWiki. Chỉ dùng phần RbSQLi đã lấy mẫu ở bước 71 thuộc nhánh train theo hàm băm cấu trúc ở bước 72. Giới hạn 12 dòng bổ sung cho mỗi cấu trúc, có 10.811 cấu trúc mới theo hàm shape. Phần mới không trùng khóa chuẩn hóa với train cũ hoặc các tập đã đối chiếu ở bước 85. Kiểm tra này không loại trừ mọi trường hợp tương đồng về nghĩa.

| Nhãn nhóm | Train cũ | Bổ sung | Train V5 |
|---|---:|---:|---:|
| Lành tính | 12.396 | 26.000 | 38.396 |
| Stacked | 1.663 | 5.899 | 7.562 |
| Union | 1.718 | 4.105 | 5.823 |
| Time | 1.231 | 4.026 | 5.257 |
| Khác | 1.070 | 3.781 | 4.851 |
| Boolean | 733 | 1.790 | 2.523 |
| Error | 193 | 399 | 592 |
| Comment bypass | 31 | 0 | 31 |

Cả hai nhánh khởi tạo từ cùng trọng số và từ điển V2, dùng AdamW với tốc độ học 0,0005, batch tối đa 64, hai epoch, mỗi epoch lấy 65.035 lượt có hoàn lại theo quy tắc cân bằng nhóm V4. Sắp theo độ dài trong từng khối 1.024 rồi xáo thứ tự batch. Mỗi seed đều chạy cả nhánh đối chứng 19.035 dòng và nhánh mở rộng 65.035 dòng. Số lần cập nhật bằng nhau. Tỷ lệ lớp và trọng số lấy mẫu thay đổi theo dữ liệu, nên phép so sánh đo tác động chung của việc mở rộng. V4 là mốc lịch sử có lịch huấn luyện khác.

Ba seed chỉ đo biến động khi huấn luyện bổ sung từ cùng một checkpoint. Giữ ngưỡng 0,5 cho 108.004 mẫu đã dùng khi phát triển. RbSQLi có nhãn quy tắc và dữ liệu do AI hỗ trợ, đồng thời góp dữ liệu train. Mendeley chứa câu SQL hoàn chỉnh. Nhãn nhóm Mendeley và Kaggle do quy tắc suy ra. Chưa dùng tập frozen. Chưa thể suy rộng các chỉ số này cho mọi tình huống thực tế.

## Tái lập

Sau khi chuẩn bị dữ liệu và trọng số V2–V4, chạy lần lượt các lệnh sau từ thư mục dự án.

```powershell
python scripts/85_expand_v5.py
python scripts/86_train_v5.py
python scripts/87_evaluate_v5.py
python scripts/88_viwiki_v5.py
```

Trọng số ở `models/v5/` trên máy huấn luyện. [Chia tập](v5_split.json) · [Huấn luyện](v5_training.json) · [Kết quả theo nhóm](v5_evaluation.json) · [Khảo sát tiếng Việt](v5_viwiki.json)
