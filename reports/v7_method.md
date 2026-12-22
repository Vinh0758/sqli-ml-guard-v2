# Char-CNN V7 · Mở rộng dữ liệu có nhãn

**Giữ V6 làm mốc khi ưu tiên giảm bỏ sót.** V7 giảm cảnh báo nhầm trên ba nguồn nhưng bỏ sót thêm trung bình 256 dòng Mendeley, 179 câu SuperviZ25 và 18 tham số HttpParamsDataset. Chưa đề xuất thay mô hình đang phục vụ hay bật chặn tự động.

## Kết quả trung bình ba seed ở ngưỡng 0,5

Mỗi ô là số cảnh báo nhầm / số bỏ sót, làm tròn một chữ số thập phân khi cần. Không cộng các nguồn vì đơn vị và cách gán nhãn khác nhau.

| Nguồn | Số mẫu | V6 | V7 |
|---|---:|---:|---:|
| Kaggle | 375 | 0 / 1,7 | 0 / 2 |
| RbSQLi | 89.041 | 0 / 0 | 0 / 0 |
| Mendeley | 18.588 | 399,3 / 987 | 254,7 / 1.243 |
| Yêu cầu HTTP | 576 | 43 / 32,7 | 26 / 33,7 |
| SuperviZ25 | 41.450 | 10.654 / 282,7 | 6.286,3 / 461,7 |

F1 trung bình trên Mendeley giảm từ 92,29% còn 91,47%. RbSQLi cùng nguồn với train và có nhãn yếu. Trên 73 yêu cầu HTTP dương, tỷ lệ phát hiện trung bình giảm từ 55,25% còn 53,88%. Mẫu nhỏ và nhãn ở cấp yêu cầu nên cần kiểm tra thêm trước khi khái quát.

Trên 773 tham số dương mới, tỷ lệ phát hiện giảm từ 91,98% còn 89,65%. Xét riêng 517 tham số có cấu trúc mới, tỷ lệ này giảm từ 91,62% còn 89,43%. Nhóm 517 là tập con của 773.

## Dữ liệu và huấn luyện

Từ 177.009 dòng V6, bổ sung 2.946 ứng viên có nhãn từ train của SQLIA và 2.772 dòng RbSQLi, tổng cộng 182.727 dòng. Trong phần tăng thêm có 427 dòng lành tính và 5.291 dòng dương. Không thêm văn bản MASSIVE, SQL tham chiếu, web-attacks hoặc các tập khảo sát HTTP chưa có nhãn từng trường được xác minh.

| Nhóm dương bổ sung | Số dòng |
|---|---:|
| Union | 1.958 |
| Time | 1.468 |
| Khác | 1.016 |
| Stacked | 404 |
| Boolean | 312 |
| Error | 120 |
| Comment bypass | 13 |

Các nhãn nhóm có nguồn gốc quy tắc. RbSQLi có một phần dữ liệu do AI hỗ trợ. Đã đối chiếu khóa và loại cấu trúc xuất hiện ở các phần đánh giá của hai gói Zenodo. Bộ chia không đảm bảo loại được mọi trường hợp tương đồng ngữ nghĩa.

V7 tiếp tục từ trọng số V6 tương ứng từng seed 42, 43, 44. Giữ từ điển, dùng AdamW với tốc độ học 0,0001, một lượt qua toàn bộ dữ liệu không lấy mẫu lặp. Do có thêm lượt huấn luyện và thay đổi dữ liệu, chưa thể tách riêng nguyên nhân thay đổi chỉ số. Không dùng frozen, không chọn seed hay điều chỉnh ngưỡng dựa trên kết quả.

## Tập khảo sát

- [HttpParamsDataset của Morzeux](https://github.com/Morzeux/HttpParamsDataset/tree/926670a710283f87c05b554680facf3f9530548c), MIT. Nguồn lành tính lấy từ CSIC2010 và mẫu SQLi được tạo bằng công cụ. Trong 31.067 dòng có 30.156 dòng nhãn norm hoặc sqli. Sau giới hạn độ dài và gộp nhóm còn 22.082 khóa, trùng 21.309 khóa đã biết. Còn 773 mẫu SQLi, trong đó 517 mẫu có cấu trúc ngoài danh mục cũ. Chỉ diễn giải recall, không suy ra FPR hoặc hiệu quả phân loại hai lớp. Các mẫu giữ lại sau lọc có thể khó hơn phân bố gốc.
- [Ba tập HTTP](http_external.md) có 503 yêu cầu nhãn lành tính và 73 yêu cầu nhãn SQLi. Dùng điểm cao nhất của các giá trị thuộc phạm vi xử lý. Nhãn cấp yêu cầu có thể liên quan tới trường nằm ngoài phạm vi này.
- [SuperviZ25-SQL](https://zenodo.org/records/17086037) đo phân loại câu SQL hoàn chỉnh, không đại diện cho tham số HTTP. Dùng lại mẫu của bước 95 sau khi đối chiếu V7. Các nguồn cũ đã được xem khi phát triển nên không phải đánh giá mù.
- [SQL Injection Attack Dataset](https://data.mendeley.com/datasets/mmc4sdmnrc/1) có 47.463 dòng đọc được từ CSV, gồm 18 đặc trưng và nhãn. Không dùng để huấn luyện mô hình ký tự do thiếu chuỗi truy vấn.

## Tái lập

Chuẩn bị dữ liệu, chỉ mục và trọng số các bước trước đến 102. Lưu payload_full.csv tại phiên bản GitHub nêu trên thành data/raw/http_params.csv. Chạy lần lượt từ thư mục dự án.

```powershell
python scripts/103_train_v7.py
python scripts/92_evaluate_v6.py --version v7
python scripts/104_http_params.py
python scripts/105_v7_surveys.py
```

Tệp train ở data/processed/v7/train.csv, trọng số ở models/v7/ trên máy huấn luyện. [Chia tập](v7_split.json) · [Huấn luyện](v7_training.json) · [Theo nhóm](v7_evaluation.json) · [Tham số HTTP](http_params.json) · [Khảo sát](v7_surveys.json)
