# V33 – Đặc trưng ký tự và các nhóm SQLi bị bỏ sót nhiều lần

Ngày 24/12/2026. Thử nghiệm ngoại tuyến, không mở frozen. Giữ nguyên hệ thống hiện tại vì báo nhầm tăng mạnh trên ECML và số phát hiện giảm trên ModSecurity.

## Huấn luyện

Chạy scripts/177_structure_v33.py và scripts/178_train_v33.py sau V32. Đối chiếu nhãn và mã nhóm theo thứ tự yêu cầu với dữ liệu V31. Tính từng đặc trưng trên từng trường rồi lấy giá trị lớn nhất của từng đặc trưng trong yêu cầu. Dùng sáu điểm nền V30 cùng Extra Trees 256 cây, tối thiểu 5 mẫu mỗi lá, seed 42. Dùng năm phần dev theo nhóm và giới hạn 6 báo nhầm trên 344 mẫu âm như V30.

| Đầu vào | Phát hiện trên 151 mẫu dương dev | Báo nhầm |
|---|---:|---:|
| V30 đối chứng | 113 | 6 |
| Thêm tỷ lệ ký tự phân biệt, chữ số, ký tự ngoài chữ và số không phải khoảng trắng, khoảng trắng | 121 | 6 |
| Thêm log độ dài, tần suất chuyển loại ký tự và tỷ lệ độ dài chuỗi ký tự từ dài nhất | 105 | 6 |
| Thêm cả bảy đặc trưng | 107 | 6 |

Chọn phương án bổ sung bốn tỷ lệ theo số phát hiện ngoài từng phần dev. Chốt ngưỡng 0,490322 trước khảo sát. Xem v33_training.json. Dev đã tham gia chọn cấu hình và ngưỡng, các khảo sát cũ đã xem nhiều lần.

## Đối chiếu

Chạy scripts/179_audit_v33.py. Hai cột phiên bản ghi số phát hiện / báo nhầm, V32 tính cả hai mức. Cột cuối ghi số mẫu V33 tìm lại trong số mẫu dương mà V27, V28, V29 và cả hai mức V32 đều bỏ sót. Các phiên bản dùng chung mô hình nền. Không coi các lần bỏ sót là quan sát độc lập.

| Nguồn | V32 | V33 | Tìm lại / bỏ sót chung |
|---|---:|---:|---:|
| HTTP | 65 / 26 | 68 / 36 | 2 / 6 |
| ECML | 270 / 427 | 272 / 970 | 5 / 19 |
| WAMM | 328 / 4 | 322 / 2 | 0 / 50 |
| ModSecurity | 5286 / 5 | 5208 / 4 | Không có mẫu bỏ sót chung |
| Micro | 17 / — | 19 / — | 2 / 4 |
| Web19 | 4 / — | 5 / — | 1 / 2 |

HTTP còn 6 lỗi chung thuộc 3 nhóm cấu trúc, V33 tìm lại 2 mẫu cùng nhóm. ECML có 19 lỗi chung thuộc 16 nhóm, tìm lại 5 mẫu thuộc 5 nhóm. So với V32 trên ECML, V33 thêm 7 phát hiện và mất 5, trong khi tăng 543 báo nhầm. Trên ModSecurity, thêm 1 và mất 79. WAMM có 50 lỗi chung thuộc 23 nhóm, riêng nhóm lớn nhất chiếm 28/50. Ưu tiên kiểm tra nhãn theo nhóm và đánh giá thêm trên nguồn độc lập trước khi sử dụng các tỷ lệ ký tự. Không dùng mẫu khảo sát để huấn luyện. Xem v33_results.json cho cả tám nguồn.

## Nguồn mới

Chạy scripts/180_golang_v33.py với processed.zip từ [Zenodo 17538452](https://zenodo.org/records/17538452) lưu tại data/raw/golang33.zip. Chỉ đọc uri và target của modsec_audit.csv. Trong 20.008 dòng có 74 dòng nhãn sql_injection. 61 dòng không có truy vấn phù hợp. Cả 13 dòng còn lại có ít nhất một khóa giá trị trùng với chỉ mục cũ hoặc giá trị ở lớp khác trong cùng nguồn sau chuẩn hóa. Đây là cách lọc chặt, không chứng minh toàn bộ yêu cầu trùng nhau. Không coi các nhãn tấn công khác là bình thường. Không tính chỉ số trên tập rỗng. Xem v33_golang.json. Dữ liệu, điểm từng mẫu và trọng số chỉ lưu cục bộ.
