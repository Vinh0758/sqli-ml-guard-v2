# SQLi Guard V3 • Đánh giá ngưỡng chuyển tầng ngày 22/12/2026

V3 dùng trọng số LR và Char-CNN V2. Khoảng chuyển tầng đổi từ [0,20; 0,80]
sang [0,01; 0,90], gồm hai đầu. Ngưỡng phân loại vẫn là 0,5. Đây là điều
chỉnh định tuyến, không phải hiệu chỉnh xác suất hoặc huấn luyện lại mạng.
Giữ V1 trên web ở chế độ monitor. Chưa khuyến nghị bật chặn tự động.

## Thiết kế và giới hạn

Trên toàn bộ 759 mẫu validation Kaggle cũ, cả 14 mẫu SQLi V2 bỏ sót đều
dừng ở tầng LR. CNN nhận ra 11 mẫu trong số đó khi chạy riêng.
Ba nguồn có nhãn đã được khảo sát ở V2. Vì vậy phần giữ lại dưới đây
chỉ tách khỏi bước chọn ngưỡng V3, không phải kiểm định độc lập cuối cùng.

Dùng chữ số hex đầu của SHA-256 khóa nhóm để chia hai phần. Nhóm 0–7 dùng
chọn ngưỡng, 8–f dùng đối chiếu. RbSQLi nhóm theo khuôn cấu trúc của bước 72,
hai nguồn khác nhóm theo chuỗi đã chuẩn hóa và che số. Thử 40 cặp ngưỡng,
tối đa hóa trung bình F1 ba nguồn với trọng số bằng nhau trên 110.126 mẫu
phát triển. Khi bằng điểm ưu tiên ít lượt gọi CNN hơn. Khóa lựa chọn trước
khi đối chiếu trên 108.004 mẫu còn lại. Không dùng tập frozen.

## So sánh cùng mẫu giữ lại

F1 tính theo phần trăm, số trong ngoặc là khoảng tin cậy 95% từ 2.000 lần
bootstrap ghép cặp theo nhóm, seed 42. FP là báo nhầm, FN là bỏ sót theo
nhãn nguồn. Chỉ số RbSQLi làm tròn gần 100 dù vẫn còn 3 FP ở V3.

| Nguồn | Số mẫu | F1 V2 | F1 V3 | FP V2 → V3 | FN V2 → V3 | Số mẫu qua CNN V2 → V3 |
|---|---:|---:|---:|---:|---:|---:|
| Kaggle | 375 | 97,40 (94,44–99,45) | 99,36 (97,84–100) | 0 → 0 | 4 → 1 | 24 → 325 |
| RbSQLi | 89.041 | 99,981 (99,964–100) | 99,994 (99,983–100) | 9 → 3 | 0 → 0 | 330 → 14.862 |
| Mendeley | 18.588 | 69,84 (68,65–70,98) | 88,85 (88,25–89,45) | 492 → 703 | 4.036 → 1.300 | 7.239 → 17.625 |

Mendeley tăng 19,01 điểm F1 (KTC 95% từ 18,08 đến 20,02 điểm), đổi lại
211 cảnh báo nhầm tăng thêm. Kaggle có khoảng chênh lệch chạm 0.
Không đối chiếu trực tiếp với các tỷ lệ trên toàn tập ở báo cáo V2.
RbSQLi có nhãn yếu và dữ liệu AI hỗ trợ. Mendeley cũng có nguồn gốc Kaggle.
Đọc [số liệu theo từng nguồn](v3_routing.json) để đối chiếu CNN độc lập.

## Khảo sát HTTP ngoại tuyến

Dùng [Synthetic HTTP Requests Dataset for AI WAF Training](https://huggingface.co/datasets/notesbymuneeb/ai-waf-dataset)
của notesbymuneeb (MIT). Đọc bản ghi dạng văn bản, không gửi yêu cầu.
Trong 11.949 dòng, loại 7.006 không có trường dùng được, 806 trùng nhóm với
train hoặc nguồn chọn ngưỡng, 1.016 trùng tổ hợp giá trị và 36 dòng lỗi
hoặc vượt giới hạn. Không đưa dữ liệu vào train. Mỗi yêu cầu được tính một
lần nếu có ít nhất một giá trị query hoặc chuỗi trong JSON bị cảnh báo.

| Nhãn HTTP | Yêu cầu | Cảnh báo V2 | Cảnh báo V3 |
|---|---:|---:|---:|
| Bình thường | 2.049 | 1 | 70 |
| Độc hại, nhiều loại | 1.036 | 156 | 327 |

Nhãn độc hại chung không cho phép tính recall SQLi. Chênh lệch ở nhóm
bình thường là lý do cần kiểm định thêm trước khi triển khai. Trên 300 yêu cầu
chọn ngẫu nhiên sau khi làm nóng, p50/p95 tính bằng ms cho phần phân loại
là 1,29/2,63 với V2, 2,68/4,98 với V3 và 1,07/2,29 với CNN riêng.
Đây là một lần đo trên CPU, không gồm HTTP hoặc PostgreSQL.

Bổ sung [nhật ký Zenodo](https://doi.org/10.5281/zenodo.17178461) đã ẩn danh.
Từ 905 giá trị biểu mẫu POST khớp với tên trường có cảnh báo SQLi, giữ
267 nhóm mới. V2 cảnh báo 176 và V3 cảnh báo 246. Đây là khảo sát ngoại
tuyến ngoài phạm vi middleware hiện tại. Không lấy cảnh báo WAF làm nhãn
chuẩn. Không cộng số nhóm này với số yêu cầu HTTP.
Trên 464 giá trị GET trước đó, số cảnh báo tăng từ 310 lên 413.
Trên 192.447 tiêu đề Wikipedia và 58.482 bình luận Lazada, số cảnh báo
lần lượt tăng từ 0 lên 68 và từ 0 lên 178. Chưa có nhãn chuẩn cho các nguồn này.
