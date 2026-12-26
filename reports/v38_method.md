# V38 – Tăng tốc suy luận V31 và V31b

Ngày 24/12/2026. Thử nghiệm cục bộ, giữ trọng số, đặc trưng và ngưỡng V31, V31b. Không huấn luyện lại, không mở frozen, chưa tích hợp vào web hay tiện ích.

## Kết quả đo trên CPU

Chạy scripts/191_benchmark_v38.py sau V37. Lấy 144 yêu cầu HTTP theo cùng seed 42 như V37, khởi động 10 lượt, hai luồng CPU. Xáo trộn thứ tự bốn đường suy luận ở mỗi lượt. Mỗi đường tính lại đủ sáu điểm đầu vào từ các trường HTTP. So sánh với bản gốc trong cùng lượt đo vì tải máy ảnh hưởng kết quả. Không tính tải mô hình, chuyển đổi cây, phân tích HTTP hoặc mạng.

| Mô hình | Cách chạy | Nền TB ms | Kết hợp TB ms | Trung vị tổng ms | P95 tổng ms | Yêu cầu/giây |
|---|---|---:|---:|---:|---:|---:|
| V31 | Gốc | 13,73 | 28,05 | 40,96 | 53,49 | 23,93 |
| V31 | V38 | 13,63 | 0,27 | 12,82 | 21,84 | 71,94 |
| V31b | Gốc | 13,76 | 28,09 | 40,66 | 55,82 | 23,90 |
| V31b | V38 | 14,04 | 0,32 | 13,18 | 23,01 | 69,62 |

Thông lượng tuần tự tăng 3,01 lần cho V31 và 2,91 lần cho V31b. Thời gian còn lại chủ yếu ở sáu mô hình nền. Lượt đo sơ bộ trước khi tách hàm tính đặc trưng đạt 63,6 và 62,9 yêu cầu/giây. Chưa đo tải đồng thời, bộ nhớ lúc chạy hoặc tốc độ theo lô.

## Triển khai và xác minh

PackedForest trong src/sqliguard/forest38.py chuyển các cây thành mảng NumPy một lần khi nạp. Hàm score nhận một vector sáu điểm hữu hạn, chuyển sang float32 như đầu vào cây gốc. Mỗi bước duyệt đồng thời các cây, giữ nguyên chỉ số khi đã tới lá. Cộng xác suất tại lá theo thứ tự cây ban đầu. Chỉ hỗ trợ Extra Trees nhị phân nhãn 0, 1 với xác suất nút đã chuẩn hóa. Giữ predict_proba cho các lô lớn. Khi đổi phiên bản thư viện hay trọng số, chạy lại phép đối chiếu.

Trên 10.545 yêu cầu từ tám khảo sát V37, MWAD, AIWAF và phần OJS giữ riêng, từng mô hình cho điểm trùng khớp tuyệt đối với predict_proba trên cùng đầu vào. Không có quyết định lệch trong 576 lần chấm trực tiếp sau khởi động (144 yêu cầu × 4 đường). Kiểm thử thêm các điểm sát ngưỡng chia, cây chỉ có nút gốc và dữ liệu ngoài miền hỗ trợ. Xem v38_benchmark.json. Kết quả này xác nhận tính tương đương trên mẫu kiểm tra, không suy ra khả năng phát hiện tốt hơn.

## Nguồn mới ngoài miền HTTP

[Zenodo 17316990](https://zenodo.org/records/17316990) cung cấp ba bảng tính. Lưu dataset_boolean-based queries.xlsx, dataset_error-based queries.xlsx và dataset_union-based queries.xlsx lần lượt thành Tai_lieu/Excel/v38_boolean.xlsx, Tai_lieu/Excel/v38_error.xlsx và Tai_lieu/Excel/v38_union.xlsx. Chạy scripts/192_shift_v38.py. Chỉ đọc cột Queries từ các tệp đã kiểm tra SHA-256, không thực thi câu lệnh. Đối chiếu group_key với chỉ mục cũ, MWAD, AIWAF normal và OJS. Loại một lần lặp, còn 449 khóa. Có 448/450 chuỗi ban đầu bắt đầu bằng từ khóa mở đầu câu lệnh SQL. Nguồn này thiếu mẫu âm và khác đầu vào HTTP thực tế. Chưa xác minh độc lập từng nhãn hoặc các biến thể gần nhau.

| Nhóm theo tác giả | Số khóa | V31 cảnh báo | V31b cảnh báo |
|---|---:|---:|---:|
| Boolean | 150 | 135 | 141 |
| Error | 150 | 141 | 146 |
| Union | 149 | 140 | 145 |
| Tổng | 449 | 416 | 432 |

Điểm V38 khớp cả 449 mẫu cho từng mô hình. Xem v38_shift.json. Không gộp vào F1 của V37. [Zenodo 20555856](https://zenodo.org/records/20555856) có 5.000 yêu cầu bình thường nhưng 438 đường dẫn có truy vấn chỉ chứa trường mã CSRF. Đã loại nguồn này. Vòng này chưa có tập HTTP hai lớp độc lập mới đủ điều kiện.
