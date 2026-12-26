# V43 – Thử nghiệm với dữ liệu người dùng

Ngày 26/12/2026. Nguồn và quy trình gán nhãn chưa xác minh. Giữ tệp gốc riêng trên máy. Trạng thái quarantine trong [kiểm kê](v43_inventory.json) áp dụng cho dữ liệu chính thức. Theo yêu cầu của người dùng, huấn luyện thử một mô hình văn bản riêng bằng nhãn tạm.

## Kiểm kê

Script 200 đọc 100.000 sự kiện, 14 cột, không thấy ô trống hoặc ID trùng. Có 31.310 chuỗi khác nhau, 18.332 sau chuẩn hóa và 12.306 nhóm sau khi che chữ số. Nhóm lớn nhất có 2.989 dòng. Có 799 nhóm mang nhiều nhãn loại tấn công. Các nhãn trộn lẫn vị trí đầu vào và kỹ thuật nên chưa thích hợp cho phân loại đa lớp.

Tám nhóm trùng ít nhất một tập trong kiểm kê V40. Còn 12.298 nhóm với 1.595 cấu trúc, trong đó 1.575 cấu trúc chưa thấy trong các tập V40. Không kiểm tra nội dung tập kiểm định cuối. Mức mới phụ thuộc quy tắc gom nhóm.

## Huấn luyện thử

Chạy scripts/200_audit_v43.py rồi scripts/201_train_v43.py bằng môi trường dự án. Script 201 giữ một chuỗi đầu tiên mỗi nhóm và loại các cấu trúc có trong V7, Kaggle validation và tệp ứng viên Mendeley. Phạm vi lọc cấu trúc này khác kiểm kê V40. Chia 80/20 theo cấu trúc với seed 42, thu được 1.263 cấu trúc huấn luyện và 316 cấu trúc khảo sát.

Dùng hồi quy logistic SGD trên đặc trưng ký tự dài 3–5 sau chuẩn hóa. Đối chứng dùng 182.727 mẫu V7. V43 thêm 9.561 mẫu giả định dương với trọng số 0,5, tổng 192.288 mẫu. Trọng số này là lựa chọn thử nghiệm vì chưa có xác nhận nhãn. Chỉ dùng văn bản đầu vào. Không đưa địa chỉ IP, trạng thái chặn, loại tấn công hoặc thông tin phản hồi vào đặc trưng.

Đây là thử nghiệm riêng ở cấp chuỗi. Không so sánh trực tiếp với mô hình tổng hợp cấp yêu cầu V31 hoặc V42. Kho 2.280 mẫu giữ lại chỉ có nhãn dương tạm. Tập xác thực Kaggle đã được dùng trong các vòng nghiên cứu trước. Cả hai đều là khảo sát.

## Kết quả

| Số mẫu | Đối chứng | V43 |
|---|---:|---:|
| Kaggle phát hiện đúng trên 160 SQLi | 122 | 140 |
| Kaggle báo nhầm trên 599 mẫu thường | 0 | 0 |
| Tệp mới được cảnh báo trên 2.280 mẫu giữ lại | 777 | 2.074 |

V43 giảm 18 lượt bỏ sót trên Kaggle và tăng 1.297 cảnh báo trên tập giữ lại. Chưa biết bao nhiêu cảnh báo ở nguồn mới là đúng vì nhãn chưa xác minh. Không thể ước lượng báo nhầm từ nguồn này. Giữ V31 làm ứng viên chính. [Số đếm và mã băm](v43_results.json).
