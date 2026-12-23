# V28 – Giảm báo nhầm bằng Extra Trees

Thử nghiệm ngoại tuyến ngày 23/12/2026. Giữ nguyên V13 và hàng rà soát V27. Không mở frozen.

## Huấn luyện

Chạy scripts/167_train_v28.py sau script 160. Dùng năm điểm biên đã lưu, huấn luyện Extra Trees với 256 cây, tối thiểu 5 mẫu mỗi lá, seed 42. Mô hình xét cả các trường hợp đồng thuận và cần đủ năm điểm. Không áp dụng số đo tốc độ V27 cho V28.

Dùng 495 yêu cầu dev, chia năm phần theo nhóm cũ. Chọn giới hạn thử nghiệm 6 báo nhầm trên 344 mẫu âm, khoảng một nửa mức 13 của V27. Lấy ngưỡng chặt hơn giữa dự đoán ngoài từng phần và dự đoán sau khi học lại toàn bộ dev. Ngưỡng 0,441296 cho 95/151 phát hiện và 6/344 báo nhầm ngoài từng phần. Dev tham gia chọn ngưỡng, các nguồn khảo sát đã được xem qua nhiều phiên bản. Chưa có kiểm định độc lập cuối cùng.

## Đối chiếu

Mỗi ô là số SQLi phát hiện và số báo nhầm. V27 tính cả đề nghị rà soát. Xem v28_results.json để biết số mẫu phát hiện thêm và số bị mất theo từng nguồn.

| Nguồn | Dương / âm | V27 | V28 |
|---|---:|---:|---:|
| HTTP | 73 / 503 | 55 / 19 | 59 / 18 |
| ECML | 292 / 3165 | 264 / 372 | 261 / 307 |
| WAMM | 392 / 113 | 336 / 11 | 317 / 1 |
| ModSecurity | 5308 / 53 | 5307 / 7 | 5243 / 3 |

Trên HTTP, V28 tìm thêm 5 và bỏ mất 1 trường hợp. Nếu giữ các tỷ lệ HTTP khi có 100 SQLi trong 100.000 yêu cầu, dự kiến khoảng 81 cảnh báo đúng và 3.575 báo nhầm, tương ứng precision 2,21%. Đây là mô phỏng với giả định phân bố trong từng lớp giữ nguyên.

V28 tìm lại 6 mẫu thuộc 6 nhóm từng bị cả năm mô hình bỏ sót ở vyy_positive. Nguồn này liên quan đến huấn luyện trước đây và chỉ có mẫu dương. Không tìm lại mẫu đồng thuận âm nào trên HTTP, ECML hay WAMM. Mức giảm phát hiện trên WAMM và ModSecurity là lý do giữ V28 ở mức thử nghiệm.

## Khảo sát tiếng Việt

Chạy scripts/168_vsfc_v28.py với data/raw/vsfc.txt từ [tệp câu TEST của UIT-VSFC](https://drive.google.com/uc?id=1aNMOeZZbNwSRkjyCWAGtNCMa3YrshR-n&export=download) theo [mã nguồn UIT NLP](https://huggingface.co/datasets/uitnlp/vietnamese_students_feedback/blob/7b56c6cb1c9c8523249f407044c838660df3811a/vietnamese_students_feedback.py). Kiểm tra SHA-256, lọc khóa như V27 và đối chiếu thêm Test.csv của UIT-ViSFD. Chỉ dùng để khảo sát cảnh báo trên từng câu. Bộ dữ liệu gắn nhãn chủ đề và cảm xúc, thiếu nhãn SQLi.
Sau lọc còn 3.165/3.166 câu. V27 cảnh báo 1 lần, V28 không cảnh báo. Xem v28_vsfc.json.
