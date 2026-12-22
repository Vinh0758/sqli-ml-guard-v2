# So sánh mô hình phát hiện SQLi

**Đề xuất thử Char-CNN V2 ở chế độ ghi nhận cảnh báo** nếu ưu tiên tốc độ và giảm bỏ sót. Giữ V1 trên dịch vụ hiện tại cho tới khi quyết định chuyển. Chưa khuyến nghị chặn tự động.

## 108.004 mẫu theo nguồn

Mỗi ô ghi số cảnh báo nhầm / số bỏ sót theo nhãn của từng nguồn. Cả bốn cấu hình dùng cùng hàng dữ liệu trong mỗi phép so sánh.

| Nguồn | Mẫu | Cascade V1 | Cascade V2 | Cascade V3 | Char-CNN V2 |
|---|---:|---:|---:|---:|---:|
| Kaggle | 375 | 0 / 0 | 0 / 4 | 0 / 1 | 0 / 1 |
| RbSQLi | 89.041 | 40.313 / 112 | 9 / 0 | 3 / 0 | 1 / 0 |
| Mendeley | 18.588 | 3.852 / 1.683 | 492 / 4.036 | 703 / 1.300 | 699 / 1.318 |

V3 giảm 18 lần bỏ sót so với CNN trên Mendeley và thêm 4 cảnh báo nhầm. F1 của CNN thấp hơn khoảng 0,092 điểm phần trăm (khoảng tin cậy 95% cho chênh lệch từ −0,150 đến −0,039 điểm phần trăm, bootstrap theo nhóm 2.000 lần).

RbSQLi chiếm phần lớn mẫu, dùng nhãn theo quy tắc và có dữ liệu do AI hỗ trợ. Một phần khác của nguồn này đã bổ sung cho train V2. Mendeley có câu SQL hoàn chỉnh, khác giá trị tham số HTTP. Các tập đã được xem trong quá trình phát triển. Không gộp thành độ chính xác đại diện cho triển khai thực tế. Chưa sử dụng tập frozen trong phép so sánh này.

## 3.085 yêu cầu HTTP ngoại tuyến

| Cấu hình | Báo nhầm / 2.049 lành tính | Cảnh báo / 1.036 độc hại | p50 (ms) | p95 (ms) |
|---|---:|---:|---:|---:|
| Cascade V1 | 70 | 290 | 1,285 | 3,312 |
| Cascade V2 | 1 | 156 | 1,235 | 2,902 |
| Cascade V3 | 70 | 327 | 2,435 | 5,420 |
| Char-CNN V2 | 70 | 327 | 0,953 | 2,673 |

Nhãn độc hại bao gồm nhiều loại tấn công nên cột thứ ba không đo recall SQLi. Một yêu cầu được tính cảnh báo nếu ít nhất một giá trị bị đánh dấu. Độ trễ chỉ đo phân loại trên cùng 300 yêu cầu, seed 42, sau 10 lượt làm nóng, hai luồng PyTorch. Kết quả phụ thuộc máy và chưa bao gồm mạng, proxy hoặc ghi PostgreSQL.

CNN có p95 thấp nhất. Tỷ lệ báo nhầm 3,42% trên HTTP là lý do cần giám sát trước khi chặn. Khi chi phí báo nhầm cao, V2 đáng thử song song với CNN vì chỉ báo nhầm 0,049%, đi kèm rủi ro bỏ sót cao hơn trên Mendeley.

Chạy `python scripts/81_compare_deployment.py` sau khi đã tạo mô hình, dữ liệu HTTP và bộ nhớ đệm dự đoán của bước 74 và 76. [Số liệu và khoảng tin cậy](deployment_comparison.json).
