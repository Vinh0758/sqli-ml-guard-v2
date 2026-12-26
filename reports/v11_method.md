# V11 và V12 — đánh giá phát hiện SQLi ngoại tuyến

Ngày 23/12/2026. Giữ V10 cho cảnh báo HTTP ưu tiên trong nghiên cứu. Không đổi dịch vụ, không chấm frozen.

## Thiết kế

Chạy lần lượt scripts/117_train_v11.py, 118_evaluate_v11.py, 119_modsec_wp.py và 120_rescue_v12.py với môi trường và các tệp V8–V10 đã tạo. Tệp trọng số và dữ liệu chỉ lưu cục bộ.

V11 giữ nguyên LR và ba CNN V8. Tầng kết hợp học từ 54.109 dòng fit của V9 bằng logit LR cùng trung bình, độ lệch chuẩn và trung vị logit CNN. Thử hồi quy logistic và bốn cấu hình cây tăng cường (3, 7, 15, 31 lá), mỗi loại có hai cách tính trọng số theo dòng hoặc cân bằng nguồn. Chọn ngưỡng theo recall với tối đa 17 báo nhầm trên 344 HTTP âm. Xếp hạng theo tổng recall HTTP và trung bình balanced accuracy của ba nguồn trên 56.017 dòng validation. Lấy điểm lớn nhất trong các giá trị của mỗi yêu cầu.

Hồi quy logistic cân bằng nguồn thắng với 67/151 dương và 14/344 âm bị cảnh báo. HTTP dương và âm đến từ hai nguồn khác nhau nên mô hình có thể dựa vào đặc điểm nguồn. V12 thử bổ sung vào V10 bằng điểm V11 sau khi thấy kết quả V11. Không ngưỡng bổ sung nào tăng phát hiện trên tập phát triển mà đáp ứng giới hạn cho cả ba seed. Dừng trước khi đánh giá V12.

## Khảo sát

| Nguồn | V10 ưu tiên phát hiện | V11 phát hiện | V10 báo nhầm | V11 báo nhầm |
|---|---:|---:|---:|---:|
| HTTP cũ | 52/73 | 38/73 | 20/503 | 30/503 |
| HTTP Params | 773/773 | 687/773 | thiếu mẫu âm | thiếu mẫu âm |
| ModSec-WP | 5.307/5.308 | 4.847/5.308 | 7/53 | 1/53 |

V10 lấy trung bình ba lần chạy. V11 kết hợp cả ba CNN. Xem v11_evaluation.json và v11_modsec.json để tra khoảng tin cậy 95% từ 2.000 lần bootstrap theo nhóm khuôn đầu vào, seed 42. Khoảng suy biến khi không thấy lỗi không đảm bảo tổng thể không có lỗi. Các tập cũ đã được xem nhiều lần. RbSQLi có nhãn quy tắc và dữ liệu AI hỗ trợ. Mendeley có câu SQL đầy đủ. Không suy rộng accuracy gộp cho lưu lượng thực tế.

## Nguồn mới

[ModSec-WP / LightIDS, Zenodo 21872151](https://zenodo.org/records/21872151), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Lưu combined_final_dataset_augmented.xlsx thành Tai_lieu/Excel/modsec_wp.xlsx. Script 119 xác minh MD5. Chỉ đọc phương thức, URL và nhãn. Không phát lại yêu cầu. Không đưa dữ liệu thô lên GitHub.

Trong 108.883 dòng có 69.019 GET nhãn SQLi và 6.162 GET nhãn normal chứa giá trị truy vấn hợp lệ. Gom theo danh sách giá trị đã chuẩn hóa và sắp xếp còn 6.005 nhóm. Bỏ 1 nhóm mâu thuẫn và 643 nhóm có giá trị trùng chỉ mục cũ hoặc tập bổ sung. Giữ đại diện đầu tiên của 5.361 nhóm cho khảo sát sau khi khóa V11. Nhãn cấp giao dịch có thể phản ánh thành phần ngoài query. Chỉ có 53 nhóm âm thuộc 31 khuôn. Chưa rà tay đủ, chưa dùng để huấn luyện hay chỉnh ngưỡng. Không coi là kiểm thử cuối.

Hai bộ trên Hugging Face cũng được kiểm tra. LouisXO/sql-injection-clean có cờ is_poisoned và Kaveny/sql-injection chứa hội thoại. Không suy diễn nhãn SQLi từ hai nguồn này.
