# V4 · Huấn luyện bổ sung Char-CNN theo nhóm SQLi

V4 khởi tạo từ Char-CNN V2. Dùng lại 19.035 dòng train gồm Kaggle, RbSQLi và ViWiki. Không thêm dữ liệu đánh giá vào train. Bốn epoch, AdamW 0,0005, batch 64, seed 42. Mỗi epoch lấy mẫu có hoàn lại bằng kích thước train. Trọng số từng nhóm dương bằng căn bậc hai của tỷ lệ trung vị tần suất trên tần suất nhóm, giới hạn trong [0,5; 3] trước khi chia cho trung bình trọng số các dòng dương. Cách này giữ tỷ lệ hai lớp theo kỳ vọng. Nhóm comment_bypass có 31 dòng train dù được lấy 373 lượt qua 4 epoch.

## Đánh giá tại ngưỡng 0,5

Chạy lại cả hai mô hình trên cùng 108.004 dòng của phần đánh giá V3, kiểm tra khóa nhóm và nhãn với bộ nhớ đệm, kiểm tra tách mẫu theo cấu trúc trong RbSQLi. Các tập này đã được xem trong quá trình phát triển. Chưa dùng frozen. Mỗi ô lỗi ghi báo nhầm / bỏ sót.

| Nguồn | Số mẫu | V2 | V4 | F1 V2 | F1 V4 |
|---|---:|---:|---:|---:|---:|
| Kaggle | 375 | 0 / 1 | 0 / 1 | 99,36% | 99,36% |
| RbSQLi | 89.041 | 1 / 0 | 2 / 0 | 99,998% | 99,996% |
| Mendeley | 18.588 | 699 / 1.318 | 719 / 1.001 | 88,76% | 90,59% |

## Phân tích 9.279 mẫu dương Mendeley

| Nhóm | Số mẫu | V2 bỏ sót | V4 bỏ sót | V4 phát hiện và gọi đúng nhóm |
|---|---:|---:|---:|---:|
| Boolean | 2.935 | 589 | 449 | 475 |
| Union | 1.801 | 250 | 159 | 955 |
| Time | 1.801 | 134 | 109 | 1.243 |
| Error | 1.165 | 22 | 16 | 375 |
| Comment bypass | 964 | 167 | 124 | 50 |
| Stacked | 231 | 32 | 26 | 3 |
| Khác | 382 | 124 | 118 | 117 |

V4 giảm số bỏ sót ở cả bảy nhóm Mendeley. Nhóm khác có tỷ lệ bỏ sót cao nhất (30,9%). Boolean còn nhiều mẫu bỏ sót nhất. Đầu phân loại nhóm chưa đáng tin cậy, đặc biệt với stacked. Cần rà nhãn chéo giữa các nguồn trước khi tăng trọng số cho đầu này.

Tên nhóm Kaggle và Mendeley do quy tắc gán một nhãn ưu tiên, có thể bỏ qua đặc điểm đồng thời. RbSQLi dùng nhãn nguồn ánh xạ, có nhãn dựa trên quy tắc và một phần dữ liệu do AI hỗ trợ. Kaggle thiếu stacked trong phần đánh giá, RbSQLi thiếu comment_bypass. Không diễn giải nhóm vắng mặt là đạt 100%. Mendeley gồm cả câu SQL hoàn chỉnh. Chưa thể suy rộng sang lưu lượng thực, các tình huống phụ thuộc trạng thái nhiều yêu cầu hoặc hành vi của cơ sở dữ liệu.

Đây là một lần chạy, chưa tách ảnh hưởng của việc huấn luyện thêm khỏi tác động của lấy mẫu. V4 là ứng viên nghiên cứu, chưa thay mô hình đang chạy. Bước kiểm chứng ưu tiên là đối chứng cùng số epoch lấy mẫu đều, thử nhiều seed và đánh giá trên nguồn độc lập đã rà nhãn.

## Tái lập

Sau các bước 72–76, chạy `python scripts/83_train_v4.py` rồi `python scripts/84_evaluate_v4.py`. Tệp trọng số nằm trong `models/v4/charcnn.pt` trên máy huấn luyện. [Nhật ký và mã băm](v4_training.json) · [Chi tiết từng nhóm](v4_evaluation.json).
