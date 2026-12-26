# V41 – Kiểm kê dữ liệu và rà nhãn

Chạy `.venv\Scripts\python.exe scripts/197_readiness_v41.py` từ gốc dự án với dữ liệu cục bộ. Để tạo lại [báo cáo Word](../Tai_lieu/Word/Bao_cao_SQLi_Guard_V1_V40.docx), chạy `python scripts/198_report_v41.py` trong môi trường có python-docx.

[Bảng bao phủ](v41_coverage.csv) đếm nhãn hiện có của V7. [Biên bản](v41_readiness.json) ghi mã băm, số nhóm giao nhau với tập nền và số phiếu có nhãn SQLi. Mã băm HTTP chỉ xác minh chỉ mục. Chưa chấm tập kiểm định cuối.

## Rà 240 phiếu

Mở `data/interim/v41_family_review.jsonl` bằng trình soạn thảo văn bản. Mỗi dòng là một phiếu. Giữ nguyên thứ tự, id và text. Chỉ sửa family và note. Đọc văn bản ngoại tuyến, không thực thi nội dung. Nếu thiếu ngữ cảnh, chọn unsure và ghi lý do.

| family | Dấu hiệu chính |
|---|---|
| benign | Nội dung bình thường, kể cả khi nhắc tới thuật ngữ SQL |
| boolean | Kết quả phụ thuộc vào điều kiện đúng hoặc sai |
| time_based | Dựa vào thời gian phản hồi |
| error_based | Dựa vào thông tin từ lỗi cơ sở dữ liệu |
| union_based | Kết hợp kết quả từ nhiều truy vấn bằng UNION |
| stacked | Nhiều câu lệnh riêng biệt trong cùng đầu vào |
| comment_bypass | Dấu chú thích là yếu tố che giấu chính |
| other_sqli | Có căn cứ nhận diện SQLi nhưng ngoài các nhóm trên |
| unsure | Chưa đủ thông tin xác định |

Một từ khóa riêng lẻ chưa đủ để kết luận. Nếu có nhiều dấu hiệu, chọn cơ chế chính và ghi dấu hiệu phụ trong note. Chạy lại script 197 để kiểm tra định dạng. Trường family_entries đếm phiếu mang nhãn SQLi, chưa xác nhận chất lượng. Cần rà lại các trường hợp chưa rõ trước khi chốt 200–300 mẫu có nhãn nhóm.

Các phiếu lấy từ lớp dương của Kaggle validation và RbSQLi dev, loại nhóm thuộc tập nền, F4 và phần phát triển theo dev_mask. Lấy luân phiên theo nhãn có sẵn với seed 42, mỗi group_key một lần. Cách này ưu tiên độ đa dạng, không phản ánh phân bố tự nhiên. Vì nguồn đã dùng để khảo sát, không dùng các phiếu làm tập kiểm định độc lập.

## Kiểm định cuối

Rà riêng 30 mẫu trong `data/interim/f4_vi_review.csv`. Hoàn thiện F1–F4 theo [quy trình](../PROTOCOL.md), kiểm tra giao nhóm với toàn bộ dữ liệu từng dùng để huấn luyện và chọn mô hình. Giữ phiếu và dữ liệu thô trên máy. Chỉ chấm sau khi khóa mô hình và tập kiểm định.
