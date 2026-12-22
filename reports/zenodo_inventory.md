# Kiểm kê SQLIA và XGuard

**2.946 ứng viên huấn luyện thuộc 2.204 cấu trúc**, gồm 2.519 dòng nhãn SQLi và 427 dòng nhãn lành tính. Đây là chỉ mục để rà soát. Chưa thêm vào train V6, chưa huấn luyện V7 và chưa dùng các mẫu này để chọn ngưỡng.

## Nguồn

- [SQL Injection Detection Dataset and Experimental Resources, Mushib và cộng sự, 2026](https://doi.org/10.5281/zenodo.20139451), CC BY 4.0. Đọc ba phần train, val và test, không đọc lại CSV tổng hợp. Theo README trong gói, tác giả xử lý một số nhãn mâu thuẫn bằng đa số.
- [XGuard, Hatem và cộng sự, 2026](https://doi.org/10.5281/zenodo.22159171), CC BY 4.0. Đọc train, val, test và external_test trong thư mục processed. Không chạy mã kèm theo.

Hai công bố có tác giả chung. Không coi đây là hai kiểm chứng độc lập. Chỉ dùng dữ liệu văn bản và nhãn nhị phân. Các thống kê nhóm bên dưới do quy tắc của dự án gán, mỗi dòng nhận tối đa một nhóm, chưa có xác minh thủ công.

## Quy trình

Đọc 66.949 dòng. Có 12 dòng không đạt giới hạn đầu vào, 4.927 dòng thuộc nhóm mâu thuẫn nhãn và 52.738 dòng có khóa đã thấy trong 2.715.700 khóa cũ. Các điều kiện có thể giao nhau. Khóa chuẩn hóa che chữ số, vì vậy hai dòng cùng khóa không nhất thiết giống từng ký tự.

Sau lọc và gộp còn 13.748 khóa mới. Giữ đại diện theo thứ tự external_test, test, val, train. Loại cấu trúc từng xuất hiện trong chỉ mục cũ, còn 6.546 dòng thuộc 4.303 cấu trúc. Có 6.439 dòng SQLIA và 107 dòng XGuard, tất cả 107 dòng XGuard đều ở external_test với nhãn âm.

| Phần nguồn | SQLi | Lành tính |
|---|---:|---:|
| train | 3.421 | 669 |
| val | 876 | 149 |
| test | 1.118 | 206 |
| external_test | 0 | 107 |
| Tổng | 5.415 | 1.131 |

Trong train, loại tiếp cấu trúc xuất hiện ở bất kỳ dòng val, test hoặc external_test nào, kể cả dòng bị loại ở bước trước. Cũng loại cấu trúc có nhiều nhãn nhị phân. Chỉ những dòng còn lại mới có cờ train_candidate. Các phần đánh giá chưa được kiểm tra độc lập với nhau, nên không gộp thành tập frozen.

| Nhóm gợi ý | Toàn bộ giữ lại | Ứng viên train |
|---|---:|---:|
| Union | 4.101 | 1.874 |
| Boolean | 601 | 230 |
| Time | 455 | 282 |
| Error | 148 | 101 |
| Comment bypass | 70 | 13 |
| Khác | 40 | 19 |
| Lành tính | 1.131 | 427 |

Nhóm Union chiếm khoảng 74,4% ứng viên dương. Không có mẫu nào được quy tắc xếp vào nhóm stacked. Cần rà nhãn nhóm hiếm và đánh giá lại phân bố trước khi cân nhắc huấn luyện.

## Tái lập

Sau các nguồn dữ liệu đến bước 100, đặt sqlia_cleaned_dataset_package.rar và XGuard.rar trong data/raw. Cài 7-Zip và thêm 7z vào PATH hoặc dùng đường dẫn mặc định trên Windows. Chạy lần lượt `python scripts/101_prior_index.py` và `python scripts/102_zenodo_inventory.py`. Chạy lại bước 101 khi dữ liệu trước đó thay đổi.

Chỉ mục cục bộ ở `data/interim/zenodo_candidates.csv`, cột row đếm từ 0 trong từng CSV nguồn, không tính tiêu đề. Tệp này khác với zenodo_review.csv của đợt rà nhật ký trước. Mã băm kho nguồn cùng số liệu tổng hợp nằm trong [zenodo_inventory.json](zenodo_inventory.json).
