## Thí nghiệm V2 ngày 22/12/2026

Mục tiêu là đo tác động của việc thay đổi dữ liệu train. Giữ kiến trúc, 10 epoch,
seed 42, ngưỡng 0,5 và khoảng chuyển tầng LR 0,2–0,8. Thư mục models/v2 tách
khỏi các tệp V1 đang phục vụ web. Các tệp dữ liệu và trọng số không nằm trong Git.

### Dữ liệu và khả năng tái lập

1. Hoàn tất các bước tạo dữ liệu và huấn luyện V1 trong README, bao gồm bước 65.
2. Tải ZIP [RbSQLi V3](https://doi.org/10.17632/xz4d5zj5yw.3) của Mohammad Abu
   Obaida Mullick và cộng sự (2025, CC BY 4.0) thành data/raw/rbsqli_v3.zip.
   Dùng bản CSV gốc trong ZIP, đối chiếu SHA-256. Tập này có câu SQL hoàn chỉnh,
   dữ liệu công khai và dữ liệu AI hỗ trợ, nhãn phân loại bằng quy tắc.
3. Lưu viwiki-latest-all-titles-in-ns0.gz từ [Wikimedia](https://dumps.wikimedia.org/viwiki/latest/)
   thành data/raw/viwiki_titles.gz. Tệp latest có thể thay đổi. Đối chiếu SHA-256
   trong reports/v2_sampling.json để xác định cùng bản. Dữ liệu tiêu đề do cộng đồng
   Wikipedia tiếng Việt đóng góp, dùng nội bộ làm ví dụ tìm kiếm, thay gạch dưới
   bằng khoảng trắng. Không phát hành lại tiêu đề.
4. Từ thư mục dự án với .venv đã kích hoạt, chạy theo thứ tự sau.

```powershell
python scripts/71_sample_v2.py
python scripts/72_split_v2.py
python scripts/73_train_v2.py
python scripts/74_compare_v2.py
python scripts/75_review_v2.py
```

Bước 71 đọc tuần tự toàn bộ CSV, lấy mẫu Bernoulli với xác suất thiết kế 0,03
trên mỗi dòng và chọn ngẫu nhiên 200.000 tiêu đề không hoàn lại.
Bước 72 loại nhóm đã dùng ở các nguồn cũ, loại nhãn nhị phân mâu thuẫn
và chỉ giữ một dòng mỗi nhóm che chữ số của RbSQLi. Tiếp đó thay các từ
ngoài danh sách từ khóa cố định bằng dấu gạch dưới để tạo khóa cấu trúc.
Loại cấu trúc đã thấy ở các nguồn cũ. Băm SHA-256 của khóa cấu trúc để chia
100 ngăn, dùng ngăn 0–39 cho kho train, 40–99 cho dev. Lấy tối đa 6.000 mẫu
mỗi lớp từ kho train. Phần dư bị loại, không đưa sang dev.
Meta_based được gộp vào other_sqli cho đầu phụ. Chưa xác minh ánh xạ bằng Gold.

4.000 tiêu đề đầu sau lấy mẫu và lọc được **giả định** là dữ liệu tìm kiếm
bình thường để học. Các tiêu đề khác chỉ dùng đếm cảnh báo. Không dùng tiêu đề
để suy ra tỷ lệ báo nhầm. Không dùng các nguồn đã xem kết quả làm frozen.
Khi chuẩn bị F2, phải đối chiếu nguồn và khuôn mẫu vì RbSQLi có sử dụng
danh sách SQLi công khai. Phép tách theo cấu trúc không bảo đảm độc lập ngữ nghĩa.

Bước 74 chạy mỗi mô hình riêng, dùng lại dự đoán CNN cho các dòng được chuyển
tầng. Không dùng kết quả đo theo lô để kết luận tốc độ dịch vụ. So sánh F1 ghép
cặp với 2.000 lần lấy mẫu lại theo cấu trúc trên RbSQLi, theo nhóm che chữ số
trên Kaggle và Mendeley. Kết quả theo từng nguồn nằm trong comparison_v1.json
và comparison_v2.json. Không gộp các nguồn thành một chỉ số chung.

### Rà nhãn trước khi kết luận

Bước 75 tạo ba hàng đợi JSONL cục bộ, không hiển thị nhãn gốc hoặc dự đoán.
Theo PROTOCOL.md, rà ít nhất 10% mẫu ở mỗi phần có AI hỗ trợ. Hiện chỉ mới
chuẩn bị phiếu, chưa hoàn tất rà tay. Không nhập dữ liệu cá nhân vào ghi chú.
Giữ nguyên id, text và thứ tự. Chỉ sửa decision (sqli, benign hoặc unsure)
và note. Không thực thi nội dung. Quyết định chưa tự động áp dụng cho train.
