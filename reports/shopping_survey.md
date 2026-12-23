# Khảo sát V13 trên truy vấn mua hàng

Ngày 23/12/2026. V13 giữ nguyên trọng số và ngưỡng. Chưa dùng các truy vấn này để huấn luyện. Không chấm frozen.

| Nguồn | Dòng gốc | Truy vấn sau lọc | Cảnh báo | Tỷ lệ và khoảng tin cậy 95% |
|---|---:|---:|---:|---:|
| Wayfair WANDS | 480 | 477 | 27 | 5,66% (4,00–12,14%) |
| Amazon ES | 356.410 | 14.999 | 149 | 0,99% (0,60–1,49%) |
| Amazon JP | 446.053 | 17.995 | 497 | 2,76% (2,51–3,76%) |
| Amazon US | 1.818.825 | 95.821 | 3.723 | 3,89% (3,49–5,88%) |

Tổng 4.396 cảnh báo trên 129.292 truy vấn. Một truy vấn có thể xuất hiện với nhiều sản phẩm. Mỗi nhóm chuẩn hóa chỉ tính một lần, không theo tần suất lưu lượng. Các bộ tìm kiếm không có nhãn SQLi. Trường fpr trong JSON giả định truy vấn là lành tính. Chưa xác minh từng cảnh báo. Không dùng kết quả này để ước tính recall hay quyết định tự động chặn. Khoảng tin cậy dùng bootstrap 2.000 lần theo khuôn, seed 42. WANDS chỉ có 47 khuôn nên độ bất định lớn.

## Tái lập

Tải [Wayfair WANDS](https://github.com/wayfair/WANDS/tree/3b74dcf4ba29ab8ff3e6a50b5b09fc627cb882b5/dataset) query.csv thành data/raw/wands.csv và [Amazon ESCI](https://github.com/amazon-science/esci-data/tree/7916cdf6ab75a462e77f20ab40428a10923998d5/shopping_queries_dataset) shopping_queries_dataset_examples.parquet qua Git LFS thành data/raw/esci.parquet. Chạy scripts/124_shopping_survey.py sau script 123. Kiểm tra SHA-256 trước khi đọc. Dùng group_key loại trùng với chỉ mục cũ và các nguồn bổ sung trong script 123, kể cả phần MicroData validation đã giữ. Xét theo thứ tự WANDS, ES, JP, US. Nếu cùng khóa xuất hiện nhiều lần chỉ giữ đại diện đầu tiên. Không lưu nội dung truy vấn trong báo cáo.
