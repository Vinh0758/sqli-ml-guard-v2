# Kiểm kê bổ sung cho SQLi Guard

Có 82.604 dòng để khảo sát văn bản và câu SQL tham chiếu, cùng 2.772 ứng viên SQLi mới từ nguồn RbSQLi cũ. Giữ riêng hai danh sách. Chưa thêm vào train, chưa thay đổi mô hình hay sử dụng frozen.

## Phần RbSQLi chưa dùng

Dùng [RbSQLi V3 của Mohammad Abu Obaida Mullick và cộng sự](https://doi.org/10.17632/xz4d5zj5yw.3) với cùng seed 42 và khoảng lấy mẫu [0,13; 0,23), tiếp sau hai khoảng cũ. Trong 1.030.898 dòng thô có 540 dòng thuộc nhóm mâu thuẫn. Đối chiếu 1.749.468 khóa, gồm cả hai phần RbSQLi đã lấy mẫu trước và các nguồn mới, bỏ cấu trúc đã thấy. Sau lọc còn 5.060 ứng viên phía train và 7.559 phía ngoài train, tất cả đều nhãn dương. Phần ngoài train không được dùng. Phía train chỉ giữ một đại diện mỗi cấu trúc có nhóm nhãn nhất quán.

| Nhóm nhãn nguồn đã ánh xạ | Ứng viên |
|---|---:|
| Time | 1.186 |
| Khác | 997 |
| Stacked | 404 |
| Union | 84 |
| Boolean | 82 |
| Error | 19 |

RbSQLi dùng nhãn quy tắc và có dữ liệu AI hỗ trợ. Không có nhãn comment_bypass riêng trong ánh xạ nguồn. Không coi phần này là tập đánh giá độc lập hay tập huấn luyện đủ hai lớp.

## Ba nguồn mới

Đối chiếu 714.049 khóa chuẩn hóa từ quy trình các bước 96–97, gồm cả dữ liệu web-attacks. Với ba nguồn mới, giới hạn độ dài 1–1.000 ký tự, loại khóa rỗng, khóa đã thấy và nhóm có nhãn khác nhau, giữ một đại diện mỗi khóa. Các con số về cấu trúc dựa trên hàm shape của dự án. Hàm này thay thế nhiều từ bằng cùng ký hiệu nên đặc biệt thô đối với tiếng Việt. Chỉ dùng số cấu trúc để mô tả mức trùng, không suy ra số kỹ thuật tấn công.

| Nguồn | Thô | Khóa mới giữ lại | Dòng giữ lại ngoài cấu trúc cũ |
|---|---:|---:|---:|
| [Multi Class SQLI, Ahmed Ibrahim và Hasanen Alyasiri](https://doi.org/10.17632/6n67ymrwy8.1) | 38.307 | 0 | 0 |
| [SQL Create Context, b-mc2](https://huggingface.co/datasets/b-mc2/sql-create-context) | 78.577 | 66.813 | 61.120 |
| [MASSIVE, Amazon Science](https://huggingface.co/datasets/AmazonScience/massive) · vi-VN | 16.521 | 15.791 | 3.858 |

Ba nguồn công bố CC BY 4.0. Chỉ mục cục bộ lưu vị trí dòng đếm từ 0, nguồn, nhóm, phần chia và cờ trùng cấu trúc. Không xuất lại dữ liệu gốc. Toàn bộ Multi Class SQLI trùng khóa đã thấy, không có nghĩa mọi chuỗi giống hệt từng ký tự. Không dùng nhãn từ nguồn này để thay nhãn cũ.

## Khảo sát cảnh báo ở ngưỡng 0,5

| Nguồn | Seed 42 | Seed 43 | Seed 44 |
|---|---:|---:|---:|
| Câu SQL tham chiếu | 5.142 | 5.460 | 5.844 |
| Phát ngôn tiếng Việt | 0 | 0 | 0 |

SQL Create Context dùng trường answer. MASSIVE chỉ dùng utt của vi-VN, gồm 11.003 dòng train, 1.948 dev và 2.840 test sau lọc. Không thực thi SQL. Hai nguồn không có nhãn an toàn SQLi được xác minh. Số cảnh báo không phải tỷ lệ báo nhầm đã được chứng thực. Đã khảo sát kết quả, không dùng làm frozen. Giữ phần test riêng khỏi huấn luyện.

## Tái lập

Chuẩn bị các nguồn của dự án đến bước 97 và ba tệp trong data/raw, đối chiếu mã SHA-256 của bước 98.

- [Multi Class SQLI V1](https://data.mendeley.com/datasets/6n67ymrwy8/1) lưu dạng multi_sqli.zip.
- [SQL Create Context phiên bản cố định](https://huggingface.co/datasets/b-mc2/sql-create-context/tree/9d80a6a118b838d9defc3798d659a54a2ac2ff37) lưu sql_create_context_v4.json thành sql_context.json.
- [MASSIVE 1.0](https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.0.tar.gz) lưu thành massive.tar.gz.

Chạy lần lượt `python scripts/98_source_inventory.py`, `python scripts/99_source_survey.py`, `python scripts/100_rb_inventory.py`. Xem [kiểm kê](source_inventory.json), [cảnh báo từng phần](source_survey.json) và [phần RbSQLi](rb_inventory.json). Chỉ mục cục bộ ở data/interim/source_inventory.csv và data/interim/rb_candidate_index.csv. Tệp thứ hai đối chiếu với rb_candidate.csv, không phải thứ tự dòng trong kho gốc.
