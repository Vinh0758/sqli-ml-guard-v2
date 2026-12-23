# V19 — kết hợp cảnh báo V16 và V18

Ngày 23/12/2026. Giữ V13 làm mốc. Chưa triển khai hay chấm frozen.

## Cách chọn

V19 dùng lại trọng số đã khóa. V16 chọn hàng ưu tiên cao. Hàng rà soát chứa mọi cảnh báo V13 còn lại và yêu cầu bổ sung đạt ngưỡng. Tính điểm riêng cho từng trường rồi lấy tối đa theo yêu cầu. Vì vẫn giữ mọi cảnh báo V13, tổng số báo nhầm không thể thấp hơn V13.

Trên 151 dương MicroData và 344 âm WAF, xét 168 tổ hợp hai điểm SVM V18 và phần âm của khoảng cách V16. Chọn ngưỡng cao nhất giữ được tối đa dương bổ sung mà không thêm báo nhầm. Khi bằng nhau, ưu tiên khoảng cách lớn hơn với âm gần nhất sau điều chỉnh theo hệ số phạt. Cấu hình đầu chỉ cách âm gần nhất 0,00132 điểm nên thử thêm phương án yêu cầu khoảng cách trên 0,1 trước khi chấm ngoài. Cả hai chọn riêng char_wb cho phần bổ sung. V16 chỉ còn vai trò phân mức ưu tiên. Ngưỡng lần lượt khoảng -0,549 và -0,403. Xem v19_selection.json.

## Kết quả theo yêu cầu

Mỗi ô ghi số SQLi phát hiện / số báo nhầm. Hai cột cuối cộng cả hai hàng, mỗi yêu cầu tính một lần.

| Nguồn | V13 | V19 ưu tiên | V19 toàn bộ | V19 thận trọng |
|---|---:|---:|---:|---:|
| Phát triển | 87 / 13 | 87 / 13 | 92 / 13 | 89 / 13 |
| HTTP cũ | 53 / 19 | 53 / 19 | 57 / 26 | 56 / 21 |
| ECML | 264 / 368 | 264 / 346 | 269 / 443 | 269 / 394 |
| ModSec-WP | 5.307 / 7 | 5.306 / 7 | 5.307 / 7 | 5.307 / 7 |
| MicroData validation | 14 / — | 14 / — | 16 / — | 14 / — |
| dataset-v2 | 110 / 0 | 110 / 0 | 110 / 0 | 110 / 0 |
| dataset-web-attack | 4 / — | 4 / — | 4 / — | 4 / — |
| llm-dataset | 6 / 17 | 6 / 17 | 6 / 17 | 6 / 17 |

Dấu gạch ngang chỉ tập không còn mẫu âm. Khoảng tin cậy 95% từ 2.000 lượt bootstrap theo khuôn nằm trong v19_http.json. Các khảo sát cũ đã được xem nhiều lần. Hai nguồn mới có thể cùng nguồn gốc với dataset-v2. Không suy rộng kết quả cho lưu lượng thực tế.

## Tái lập

Sau V18, tải tệp test-00000-of-00001.parquet của [dataset-web-attack](https://huggingface.co/datasets/vyykaaa/dataset-web-attack/tree/d13754ff3408c64aa0e2d73e6fabbcac4f335ddc/data) và [llm-dataset](https://huggingface.co/datasets/vyykaa/llm-dataset/tree/d53d6c5713ad4733e0696f1f5ae58b26166a96be/data) thành data/raw/web19.parquet và data/raw/llm19.parquet. Chạy lần lượt scripts/137_v19_scores.py, scripts/138_select_v19.py và scripts/139_evaluate_v19.py. Chỉ dùng tập dev để chọn. Tệp điểm cục bộ không chứa văn bản.

Trong 19.918 dòng gốc, 8.821 dòng có nội dung và nhãn đủ rõ. Chỉ lấy SQLi rõ ràng hoặc normal không kèm loại tấn công. Bỏ 6.555 dòng ngoài phạm vi và 1.408 dòng trùng khóa đã biết. Gom các dòng còn lại theo giá trị chuẩn hóa, giữ 12 dương và 69 âm. Nhãn cấp yêu cầu có thể phản ánh phần ngoài query hay JSON. Chưa xác minh quyền tái phân phối, không đưa dữ liệu thô lên GitHub.
