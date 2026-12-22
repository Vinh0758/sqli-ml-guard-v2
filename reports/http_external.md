# Rà soát nguồn bổ sung cho SQLi Guard

Đã kiểm kê 414.545 dòng thô của bốn nguồn. Có hai danh sách riêng, chưa thay đổi tập huấn luyện V6, chưa dùng để chọn ngưỡng hoặc chấm mô hình.

## Yêu cầu HTTP có giá trị đầu vào phù hợp

| Tập test | Thô | Nhãn lành tính giữ lại | Nhãn SQLi giữ lại |
|---|---:|---:|---:|
| [neuroX3/MicroData](https://huggingface.co/datasets/neuroX3/MicroData) | 120.000 | 3 | 66 |
| [NetGoat AI/WAF-Bench](https://huggingface.co/datasets/netgoat-ai/WAF-Bench) | 77 | 14 | 7 |
| [puyang2025/WAF Data v2](https://huggingface.co/datasets/puyang2025/waf_data_v2) | 240.558 | 486 | 0 |
| Tổng | 360.635 | 503 | 73 |

MicroData trộn nhiều nguồn và mẫu tổng hợp. Đã loại 28.794 dòng mang nguồn ai-waf-dataset từng dùng. WAF-Bench là tập nhỏ do tác giả biên soạn, giấy phép CC BY 4.0. Với WAF Data v2 chỉ dùng giá trị query của yêu cầu normal. Loại toàn bộ 48.263 dòng anomalous vì không có nhãn SQLi riêng.

Bước 96 đọc ngoại tuyến query và chuỗi trong JSON đối với hai nguồn đầu. Không gửi yêu cầu. Loại bản ghi thiếu giá trị phù hợp, quá giới hạn hoặc chứa bất kỳ khóa nào thuộc 691.473 khóa đối chiếu cũ. Khóa chuẩn hóa che chữ số. Gom theo bộ giá trị đã sắp xếp, loại nhóm mâu thuẫn và giữ đại diện đầu tiên theo thứ tự bảng. Quy tắc này có thể bỏ cả yêu cầu mới chỉ vì một trường phổ biến trùng dữ liệu cũ. Nhãn mô tả toàn yêu cầu nên chưa thể kết luận tham số nào gây cảnh báo. Không suy rộng tỷ lệ nhãn sau lọc ra lưu lượng thực.

## Ứng viên chưa xác minh

[shengqin/web-attacks](https://huggingface.co/datasets/shengqin/web-attacks) chưa có mô tả và giấy phép rõ ràng tại thời điểm kiểm tra. Chỉ kiểm kê cục bộ. Trong 53.910 dòng có 14.941 SQLi, 20.773 normal và 18.196 XSS. Sau khi loại XSS, giới hạn độ dài, đối chiếu khóa cũ lẫn giá trị từ ba nguồn trên và gộp nhóm, còn 1.913 SQLi và 8.148 normal. Loại tiếp các cấu trúc đã thấy, còn 1.578 SQLi và 7.417 normal thuộc 5.298 cấu trúc theo quy tắc dự án.

| Nhóm suy ra bằng quy tắc | Số ứng viên |
|---|---:|
| Time | 654 |
| Boolean | 298 |
| Union | 249 |
| Khác | 193 |
| Error | 124 |
| Comment bypass | 58 |
| Stacked | 2 |

Cần xác minh quyền sử dụng, xuất xứ và nhãn trước khi cân nhắc đưa vào train. Không cộng số chuỗi này vào số yêu cầu HTTP. Không coi các nhóm suy ra là nhãn chuẩn.

## Tái lập

Đặt các tệp nguồn trong `data/raw/` theo bảng. Các phiên bản được cố định theo mã commit trên Hugging Face. Đối chiếu SHA-256 trong [thống kê HTTP](http_external.json) và [thống kê ứng viên](candidate_audit.json).

| Nguồn | Phiên bản | Tệp gốc → tên cục bộ |
|---|---|---|
| MicroData | 6428f0c213737478aee09300c9566741dc6ec13a | data/test/test-00000.parquet và test-00001.parquet → micro_test0.parquet và micro_test1.parquet |
| WAF-Bench | 674f8bdcfc2d177beaf323cb80d3d889baaff063 | test.jsonl → waf_bench.jsonl |
| WAF Data v2 | b035dc17f875f1f732c10654709abed66a4e9742 | test.parquet → waf_v2_test.parquet |
| web-attacks | 631e4ca957612c34d09176ef6ee2e0284b18955f | all.csv → web_attacks.csv |

Sau khi có dữ liệu của các bước trước đến bước 95, chạy `python scripts/96_http_sources.py` và `python scripts/97_candidate_audit.py`. Chỉ mục cục bộ đếm từ 0 theo dòng dữ liệu, bỏ qua tiêu đề. Tệp `data/processed/http_external/index.csv` dùng cho HTTP. Tệp `data/interim/web_attacks_review_index.csv` dành cho rà nhãn. Không đưa tệp thô hay chỉ mục lên GitHub.
