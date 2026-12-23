# V30 – Kết hợp điểm SVM và Extra Trees

Ngày 23/12/2026. Giữ V13 cùng hàng rà soát V27 làm mốc nghiên cứu. Chưa triển khai hoặc mở frozen.

## Huấn luyện

Sau script 169–170, chạy scripts/171_train_v30.py. V30 học lại Extra Trees của V28 với sáu cột gồm năm điểm biên cũ và điểm liên tục của SVM V29. Lấy điểm lớn nhất theo trường cho từng mô hình. Kiểm tra mã băm SVM, nhãn, nhóm cấu trúc và số phát hiện, báo nhầm của V29 theo nguồn.

Giữ 256 cây, tối thiểu 5 mẫu mỗi lá, seed 42. Trên 495 yêu cầu phát triển, chia năm phần theo nhóm và lấy ngưỡng chặt hơn giữa dự đoán ngoài từng phần và sau khi học lại để giới hạn 6 báo nhầm. Chốt ngưỡng 0,377326 trước khảo sát. Dự đoán ngoài từng phần phát hiện 113/151 và báo nhầm 6/344. Tập này tham gia chọn ngưỡng. Các khảo sát cũ được xem qua nhiều vòng. Xem v30_training.json và v30_results.json.

## Đối chiếu

Mỗi ô phiên bản ghi số SQLi phát hiện / số báo nhầm. Hai trường gained và lost trong JSON so với V29.

| Nguồn | Dương / âm | V28 | V29 | V30 |
|---|---:|---:|---:|---:|
| HTTP | 73 / 503 | 59 / 18 | 61 / 29 | 65 / 26 |
| ECML | 292 / 3165 | 261 / 307 | 264 / 372 | 270 / 427 |
| WAMM | 392 / 113 | 317 / 1 | 323 / 4 | 328 / 4 |
| ModSecurity | 5308 / 53 | 5243 / 3 | 5294 / 7 | 5286 / 5 |
| VYY | 112 / 55 | 111 / 0 | 112 / 14 | 111 / 4 |

So với V29 trên HTTP, V30 phát hiện thêm 5 và bỏ mất 1, giảm 3 báo nhầm. Nếu giữ tỷ lệ HTTP khi có 100 SQLi trong 100.000 yêu cầu, dự kiến khoảng 89 phát hiện đúng và 5.164 báo nhầm. Đây là mô phỏng. Trên ECML, thêm 6 phát hiện ròng đi kèm 55 báo nhầm tăng thêm. Chưa có cơ sở dùng V30 để tự động chặn.

## Khảo sát URL mới

Chạy scripts/172_url_v30.py với url_sqli.csv từ [miomit/url_sqli](https://huggingface.co/datasets/miomit/url_sqli/tree/d6c815cde703e2ae54a429e8d6ee0ca7b2e42ae1) lưu dưới data/raw/miomit.csv. Chỉ đọc giá trị tham số truy vấn ngoại tuyến. Loại 172 dòng trống hoặc ngoài giới hạn, 1.052 dòng có ít nhất một khóa giá trị trùng dữ liệu trước và 790 lần lặp trong nguồn. Còn 1.441 nhóm theo bộ khóa đã chuẩn hóa, không có nhóm mâu thuẫn. Cách lọc này có thể loại nhiều URL chứa giá trị phổ biến và làm thay đổi phân bố.

| Mã nguồn cung cấp | Nhóm | Cảnh báo V28 | V29 | V30 |
|---|---:|---:|---:|---:|
| 0 | 420 | 16 | 27 | 29 |
| 1 | 1021 | 1020 | 1021 | 1021 |

README không giải thích mã lớp. Chỉ báo cáo tần suất cảnh báo theo mã, không tính recall hay FPR, không dùng để huấn luyện. Xem v30_url.json. Mô hình và chỉ mục khóa nằm cục bộ trong models/v30.
