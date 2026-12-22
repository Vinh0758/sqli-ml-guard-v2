# So sánh kiến trúc và kiểm tra khả năng tổng quát hóa

Char-CNN đạt F1 cao nhất trong ba cấu hình thử nghiệm trên Mendeley và SuperviZ25. Tuy nhiên, tất cả các mô hình đều cảnh báo nhầm nhiều câu SQL hoàn chỉnh. Không dùng kết quả nội bộ làm căn cứ bật chặn tự động. Cần đánh giá riêng giá trị tham số HTTP và câu lệnh tại tầng cơ sở dữ liệu.

| Cấu hình trên SuperviZ25 | Phát hiện mẫu dương | Báo nhầm trên mẫu âm | F1 |
|---|---:|---:|---:|
| Char-CNN thử nghiệm | 96,95% | 41,33% | 30,53% |
| CNN + BiLSTM | 75,68% | 42,78% | 24,06% |
| CNN + Transformer | 95,75% | 47,27% | 27,48% |
| V6 seed 42 | 92,56% | 29,82% | 36,39% |
| V6 seed 43 | 91,88% | 28,45% | 37,24% |
| V6 seed 44 | 91,83% | 26,12% | 39,18% |

## Thiết kế so sánh

Ba mô hình học từ đầu, seed 42, ba epoch, cùng 21.268 dòng lấy từ tập train V6 theo nhóm nhãn, tỷ lệ khoảng 12%, giữ tối thiểu 100 dòng nếu có đủ. Nhóm comment_bypass chỉ có 31 dòng. Dùng chung từ điển, thứ tự batch, AdamW 0,003 và ngưỡng 0,5. BiLSTM và Transformer có lớp tích chập ký tự và gộp theo nhóm bốn vị trí. Kết quả chỉ áp dụng cho cấu hình thử nghiệm một seed. Điểm V6 được báo riêng vì lịch huấn luyện khác.

| Kiến trúc | Tham số | F1 Kaggle | F1 RbSQLi | F1 Mendeley |
|---|---:|---:|---:|---:|
| Char-CNN | 16.496 | 94,19% | 100,00% | 95,87% |
| CNN + BiLSTM | 14.640 | 95,42% | 99,99% | 85,35% |
| CNN + Transformer | 16.784 | 88,73% | 99,998% | 89,05% |

Ba tập có tổng cộng 108.004 dòng, đã được xem ở các vòng phát triển trước. RbSQLi cũng đóng góp dữ liệu train, có nhãn quy tắc và một phần dữ liệu do AI hỗ trợ.

## Khảo sát ngoài nguồn huấn luyện

[SuperviZ25-SQL trên Zenodo](https://zenodo.org/records/17086037) mô phỏng hoạt động trên một lược đồ cơ sở dữ liệu. Dùng [bản nén của tác giả](https://www.kaggle.com/datasets/grgorqutel/superviz25-sql-injection-detection-dataset), đối chiếu MD5 của dataset.csv với Zenodo. Chỉ đọc trường full_query để dự đoán ngoại tuyến, không thực thi truy vấn. Dùng nhãn nguồn, kể cả lần tấn công không thành công. Các chỉ số đo nhận diện theo nhãn, không đo khả năng tấn công thành công.

Lấy mẫu xác suất 2% từ phần test, seed 42. Trong 67.045 dòng, có 270 dòng rỗng hoặc ngoài giới hạn độ dài, 2.143 dòng thuộc nhóm mâu thuẫn nhãn trong mẫu và 2.085 dòng trùng cấu trúc với V6 train, Kaggle validation, RbSQLi dev hoặc Mendeley. Các tiêu chí có thể giao nhau. Còn 62.547 dòng trước khi giữ một đại diện mỗi khóa chuẩn hóa. Kết quả có 9.210 cấu trúc, 37.877 dòng âm và 3.573 dòng dương. Tỷ lệ lớp thay đổi do lọc và gộp nhóm. Kết quả không đại diện cho toàn bộ tệp hoặc lưu lượng HTTP. Nguồn đã được xem kết quả, không đưa vào frozen.

## Tái lập

Lưu bản nén vào `data/raw/superviz25.zip`. Sau khi chuẩn bị V6, chạy lần lượt các lệnh sau.

```powershell
python scripts/93_train_architectures.py
python scripts/94_compare_architectures.py
python scripts/95_external_superviz.py
```

[Nhật ký huấn luyện](architecture_training.json) · [Điểm theo nhóm](architecture_evaluation.json) · [Khảo sát SuperviZ25](superviz_survey.json)
