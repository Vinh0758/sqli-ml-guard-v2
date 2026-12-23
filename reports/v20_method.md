# V20 — Transformer nhẹ cho từng giá trị HTTP

Ngày 23/12/2026. Giữ V13 làm mốc nghiên cứu. V20 chưa phù hợp để thay thế V13, làm bộ lọc trước V13 hay bổ sung cảnh báo. Không đổi dịch vụ hoặc chấm frozen.

## Huấn luyện và chọn ngưỡng

Giữ 182.727 mẫu train của V7, xác minh SHA-256 theo V8. Mã hóa UTF-8 ở mức byte, giữ 64 byte đầu và 64 byte cuối nếu quá 128 byte. Lớp embedding 12 chiều, tích chập bước 4, vị trí học được, một lớp Transformer 24 chiều với hai đầu chú ý, kết hợp trung bình và cực đại có mặt nạ. Tổng 10.813 tham số. AdamW, seed 42, batch 512, bốn epoch trên CPU bốn luồng, tổng thời gian vòng học khoảng 174 giây.

Điểm yêu cầu là logit lớn nhất trong các giá trị. Chọn ngưỡng cao nhất đạt số phát hiện tối đa với tối đa 13 báo nhầm trên 344 âm phát triển, sau đó ưu tiên ít báo nhầm và epoch sớm. Epoch 2 đạt 32/151 dương, 10/344 báo nhầm. Epoch 4 có loss train thấp hơn nhưng vẫn chỉ phát hiện 32, báo nhầm 12. V13 đạt 87 và 13. Hai lớp phát triển tới từ hai nguồn khác nhau. Mới huấn luyện một seed.

## Khảo sát sau khóa ngưỡng

| Tập | SQLi V13 | SQLi V20 | Báo nhầm V13 | Báo nhầm V20 | Yêu cầu có giá trị quá 128 byte |
|---|---:|---:|---:|---:|---:|
| HTTP cũ | 53/73 | 14/73 | 19/503 | 20/503 | 122 |
| ECML | 264/292 | 182/292 | 368/3.165 | 104/3.165 | 19 |
| ModSec-WP | 5.307/5.308 | 4.387/5.308 | 7/53 | 0/53 | 2.342 |
| MicroData validation | 14/21 | 3/21 | — | — | 6 |
| dataset-v2 | 110/112 | 67/112 | 0/55 | 0/55 | 37 |
| dataset-web-attack | 4/6 | 2/6 | — | — | 0 |
| llm-dataset | 6/6 | 4/6 | 17/69 | 0/69 | 1 |

Dấu gạch ngang chỉ nguồn thiếu âm. V20 tìm thêm đúng một dương trên ECML, không tìm thêm dương ở sáu tập còn lại. Nếu cộng cảnh báo V20 vào V13, sẽ có thêm 78 báo nhầm ECML và 19 trên HTTP cũ. Trên ECML, chỉ 19 yêu cầu bị cắt ngắn trong khi V20 mất 83 phát hiện của V13. Cắt ngắn không thể giải thích toàn bộ chênh lệch. Các tập đã được dùng khảo sát qua nhiều vòng. Xem v20_http.json để tra khoảng tin cậy 95% theo 2.000 lần bootstrap nhóm khuôn.

## Đo hiệu năng

Trên cùng 576 yêu cầu HTTP cũ, PyTorch 2.16.0+cpu, hai luồng, xử lý tuần tự từng yêu cầu sau 20 lần làm nóng mỗi mô hình. Đảo thứ tự hai mô hình sau mỗi yêu cầu. Tính từ giá trị văn bản đã tách, gồm mã hóa, suy luận và gộp trường. Không tính tải tệp, phân tích HTTP, giao tiếp mạng hay ghi log.

| Chỉ số | V13 | V20 |
|---|---:|---:|
| Dung lượng tệp mô hình (byte) | 2.374.495 | 48.917 |
| Trung vị (ms) | 6,64 | 1,04 |
| Phân vị 95 (ms) | 11,60 | 2,06 |
| Yêu cầu/giây tuần tự | 140,2 | 851,0 |

V13 gồm LR, ba CNN và cây hiệu chỉnh. V20 chỉ tính checkpoint epoch 2. Dung lượng trên đĩa không phản ánh RAM. Một lượt đo cục bộ không dự báo tải đồng thời trong sản xuất.

## Tái lập

Sau bước 137 với cùng các tập đã lọc, chạy scripts/140_train_v20.py, scripts/141_select_v20.py rồi scripts/142_evaluate_v20.py bằng Python trong .venv. Giữ trọng số cục bộ. Đối chiếu nhãn, nhóm và vị trí từng yêu cầu với bộ nhớ đệm V19 trước khi so sánh.
