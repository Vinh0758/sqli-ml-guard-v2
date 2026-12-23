# Khảo sát V13 trên ECML/PKDD 2007

Ngày 23/12/2026. Dùng [bản XML lưu trên GitHub](https://github.com/msudol/Web-Application-Attack-Datasets/tree/424c6e1c1951570473d9d6c0227eaaac6fdd6d02/OriginalDataSets/ecml_pkdd) và [mô tả bài toán gốc](https://fileadmin.cs.lth.se/ai/Proceedings/ECML-PKDD%202007/DC/articles/challenge2.pdf). Tải learning_dataset_xml.zip thành data/raw/ecml_blob.zip. Chạy lần lượt scripts/128_ecml_index.py và scripts/129_ecml_survey.py sau bước 124. Script kiểm tra mã Git blob trước khi đọc. Không phát lại yêu cầu.

Trong 50.116 mẫu, chỉ xét 35.006 Valid và 2.015 SqlInjection đơn nhãn. Loại 13.449 dòng thiếu giá trị query hợp lệ hoặc ngoài giới hạn, 20.086 dòng có ít nhất một giá trị trùng với chỉ mục cũ hoặc 218.210 khóa bổ sung. Gom theo danh sách giá trị chuẩn hóa đã sắp xếp, bỏ 28 bản lặp và một nhóm mâu thuẫn. Còn 3.457 yêu cầu.

| Chỉ số | Số lượng | Ước lượng | Khoảng tin cậy 95% |
|---|---:|---:|---:|
| Phát hiện SQLi | 264/292 | 90,41% | 86,20–94,30% |
| Báo nhầm | 368/3.165 | 11,63% | 8,31–16,75% |
| Phân loại đúng | 3.061/3.457 | 88,54% | 84,32–91,63% |

Bootstrap 2.000 lần theo khuôn đầu vào, seed 42. So sánh với nhãn cấp yêu cầu, lấy điểm lớn nhất trên các giá trị query. Nhãn SQLi có thể do thành phần nằm ngoài query. Đây là dữ liệu thử thách năm 2007 đã lọc, không đại diện trực tiếp cho lưu lượng hiện nay. Loại trùng theo khóa không loại hết tương đồng cấu trúc. Dùng làm khảo sát ngoài nguồn, chưa huấn luyện hoặc chỉnh ngưỡng theo kết quả này. Không chấm frozen.
