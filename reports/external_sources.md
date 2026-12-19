# Kiểm tra nguồn bên ngoài ngày 19/12/2026

Chạy `python scripts/13_external_audit.py` sau bước 30. Báo cáo số đếm và SHA-256 nằm trong `reports/external_audit.json`. Chỉ khảo sát hai mô hình Kaggle đã lưu, không học lại. Hai nguồn đã được xem kết quả, không dùng làm frozen.

## Nhật ký HTTP

[Zenodo 17178461](https://doi.org/10.5281/zenodo.17178461), A Thirty-Day Dataset of Malicious HTTP Requests Blocked by OWASP ModSecurity on a Production Web Server, CC BY 4.0. Lưu owasp.zip dưới tên data/raw/zenodo_17178461.zip. Đọc ngoại tuyến, chỉ đối chiếu tham số GET tên đơn xuất hiện một lần với cảnh báo 942xxx chỉ rõ ARGS. Bỏ qua JSON, POST và trường hợp mơ hồ. 4.342 giao dịch có cảnh báo, 1.066 giá trị đối chiếu được. Cảnh báo WAF là nhãn yếu, nguồn này chỉ chứa lưu lượng bị chặn nên không đại diện toàn bộ lưu lượng. Không suy ra recall.

## Bình luận tiếng Việt

[trucmtnguyen, Lazada 2024](https://huggingface.co/datasets/trucmtnguyen/multimodal-product-reviews-lazada), CC BY-NC-ND 4.0. Lưu babies_toys.json dưới tên data/raw/lazada_babies_toys.json. Chỉ khảo sát nội bộ trường comment, không phân phối lại dữ liệu. Có 12.300 bản ghi, 11.870 trường comment dạng chuỗi. Chỉ một ngành hàng, chưa xác nhận nhãn an toàn, không suy ra FPR.

## Phương pháp

Bỏ chuỗi rỗng, dài quá 1.000 ký tự, trùng sau chuẩn hóa và nhóm đã có trong Kaggle thô. Thống kê theo giá trị khác nhau, không tính theo tần suất lưu lượng. Không xuất nội dung yêu cầu hoặc bình luận. Chưa đối chiếu với frozen do chưa có dữ liệu. Trước khi dùng mẫu cho nghiên cứu tiếp cần rà thông tin cá nhân và gán nhãn độc lập, ưu tiên cả nhóm hai mô hình đồng thuận lẫn nhóm bất đồng.

## Rà 464 mẫu Zenodo

Chạy `python scripts/14_review_zenodo.py`. Mỗi dòng trong zenodo_review.csv là một giá trị sau chuẩn hóa. Cột group gom biến thể số. Mã trong zenodo_summary.csv theo thứ tự LR rồi SVM, 1 là cảnh báo. Quy tắc do AI hỗ trợ, có dùng dấu hiệu cú pháp tương tự bước lọc Kaggle. Đây là nhãn yếu để sắp xếp việc rà, chưa đủ để tính recall hay khẳng định tấn công thành công.

| Mức | Cả hai im lặng | Chỉ SVM | Cả hai cảnh báo |
|---|---:|---:|---:|
| Nhiều dấu hiệu SQL cùng xuất hiện | 21 | 65 | 234 |
| Nghi vấn qua biểu thức điều kiện | 4 | 38 | 34 |
| Chưa đủ căn cứ | 50 | 10 | 8 |

Trong 21 mẫu ưu tiên thuộc 17 nhóm, có 14 mẫu liên quan độ trễ, 4 mẫu có biểu thức XML kèm dấu hiệu SQL và 3 mẫu kết hợp truy vấn. Trong 50 mẫu chưa rõ, 37 mẫu giống thẻ đánh dấu, 2 mẫu thiếu cấu trúc và 11 mẫu khác. Không tự gán các mẫu này là bình thường.

### Rà thủ công độc lập

Trước khi xem kết quả từng mẫu, chạy `python scripts/14_review_zenodo.py --blind` tại máy để xem 47 mẫu ngẫu nhiên theo seed 42. Chế độ này chỉ in mã và chuỗi đã che một số định danh phổ biến. Không chia sẻ bản xem, vì bộ lọc không bảo đảm loại hết dữ liệu riêng tư. Không chạy các chuỗi. Ghi quyết định vào data/interim/zenodo_manual.csv theo mã, giữ thứ tự. Dùng sqli khi đủ căn cứ, other khi xác định nội dung khác, unsure nếu thiếu ngữ cảnh hoặc phần bị che ảnh hưởng kết luận. Cột note ghi lý do ngắn, không chép nội dung. Chạy lại script giữ nguyên quyết định. Mẫu ngẫu nhiên không thay thế việc rà đủ 21 trường hợp ưu tiên.
