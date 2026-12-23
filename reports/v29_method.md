# V29 – Huấn luyện lại SVM ký tự

Ngày 23/12/2026. Chỉ thử nghiệm ngoại tuyến. Giữ nguyên V13 và hàng rà soát V27. Không mở frozen.

## Thiết kế

Script 169 kiểm tra SHA-256 và huấn luyện lại trên 182.727 mẫu của tập nền V8. Dùng chuỗi 2–5 ký tự, 524.288 ô băm như V18. Thay đặc trưng nhị phân bằng TF-IDF với tần suất logarit, chuẩn hóa L2. Học LinearSVC với C bằng 2 và seed 42. Điểm yêu cầu là điểm lớn nhất trong các trường. Lưu mô hình cục bộ tại models/v29/svm.joblib.

Giữ giới hạn 6 báo nhầm trên 344 mẫu âm phát triển như V28. Chốt ngưỡng −0,826392 trước khảo sát. Phát hiện 114/151 mẫu dương trên tập chọn ngưỡng. Xem v29_training.json để lấy ngưỡng chính xác và mã kiểm tra.

## Nguồn bổ sung

Dùng [khoraiss/web-exploit-payloads-eval](https://huggingface.co/datasets/khoraiss/web-exploit-payloads-eval/tree/1a453319dbc71fb9c06518d022caf6ad1ce28b1a), tệp data/train.jsonl lưu cục bộ tại data/raw/khoraiss.jsonl. Dù tên tệp là train, toàn bộ nguồn này được giữ ngoài huấn luyện. Chỉ xét nhãn sql_injection, mỗi chuỗi là một trường. Các loại tấn công khác không đại diện cho dữ liệu bình thường.

Script 170 kiểm tra SHA-256, lọc khóa group_key trùng nội bộ, chỉ mục cũ, các trường từ script 160, tập nền và các nhãn khác trong nguồn mới. Vẫn có thể tồn tại biến thể tương tự hoặc lỗi nhãn. Không suy diễn độ chính xác hay mức báo nhầm từ nguồn chỉ có mẫu dương. Những khảo sát cũ đã được xem qua nhiều vòng.

## Kết quả

Bảng ghi số phát hiện / số báo nhầm, dấu gạch ngang chỉ nguồn thiếu âm. V27 tính cả đề nghị rà soát. Cột cuối đếm mẫu SQLi V29 phát hiện khi cả năm mô hình cũ cùng âm. Chi tiết từng nguồn trong v29_results.json.

| Nguồn | Dương / âm | V27 | V28 | V29 | Thêm / mất so với V27 | Tìm lại khi cả năm bỏ sót |
|---|---:|---:|---:|---:|---:|---:|
| HTTP | 73 / 503 | 55 / 19 | 59 / 18 | 61 / 29 | 8 / 2 | 6 |
| ECML | 292 / 3165 | 264 / 372 | 261 / 307 | 264 / 372 | 4 / 4 | 3 |
| WAMM | 392 / 113 | 336 / 11 | 317 / 1 | 323 / 4 | 1 / 14 | 1 |
| ModSecurity | 5308 / 53 | 5307 / 7 | 5243 / 3 | 5294 / 7 | 1 / 14 | 1 |
| VYY | 112 / 55 | 112 / 0 | 111 / 0 | 112 / 14 | 0 / 0 | 0 |
| Khoraiss | 54 / 0 | 54 / — | 54 / — | 54 / — | 0 / 0 | 0 |

Trong 100 dòng SQLi mới có 62 khóa khác nhau, còn 54 sau đối chiếu. Cả ba phiên bản đều phát hiện 54/54 nên nguồn này chưa phân biệt được các mô hình.

V29 tìm lại 6/13 lỗi đồng thuận âm trên HTTP nhưng báo nhầm 29/503. Nếu tỷ lệ SQLi là 0,1% và các tỷ lệ theo lớp giữ như HTTP, mỗi 100.000 yêu cầu sẽ có khoảng 84 phát hiện đúng và 5.760 báo nhầm. Đây là giả định, chưa phải số đo vận hành. Giữ V29 cho nghiên cứu vì rủi ro báo nhầm và mất phát hiện trên các nguồn khác.
