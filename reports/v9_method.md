# V9 · Phân mức ưu tiên cảnh báo SQLi

**Trên 576 yêu cầu HTTP, số cảnh báo nhầm cần xem trước giảm 41,7%.** V9 giữ lại toàn bộ cảnh báo V8. Tổng số báo nhầm và số bỏ sót không thay đổi nếu rà cả hai mức. Chỉ dùng để nghiên cứu thứ tự rà soát. Không dùng điểm này để tự động chặn hoặc bỏ qua cảnh báo.

## Kết quả theo nguồn

Trung bình ba seed 42, 43 và 44. Mỗi ô ghi số dương tính thật / số cảnh báo nhầm. Cột cuối là số mẫu dương không được V8 và V9 cảnh báo.

| Nguồn | Ưu tiên cao | Cần rà | Bỏ sót |
|---|---:|---:|---:|
| Kaggle | 78 / 0 | 0 / 0 | 1 |
| RbSQLi | 23.668 / 0 | 0 / 0 | 0 |
| Mendeley | 8.401 / 338,3 | 125,3 / 73,7 | 752,7 |
| Tham số HTTP chỉ có nhãn dương | 713,3 / — | 12 / — | 47,7 |
| Yêu cầu HTTP | 45 / 37,3 | 0,7 / 26,7 | 27,3 |
| SuperviZ25 | 3.249,7 / 7.621,3 | 37,3 / 1.157,3 | 286 |

Trên HTTP, tỷ lệ báo nhầm trong 503 yêu cầu âm giảm từ 12,72% khi xét mọi cảnh báo xuống 7,42% khi chỉ xét mức cao. Recall tương ứng là 62,56% và 61,64%. Ba lượt đều ưu tiên đúng 45 trong số 73 yêu cầu dương. Số cảnh báo nhầm mức cao là 48, 30 và 34. Có 1, 1 và 0 yêu cầu dương chuyển sang cần rà. Đây là cùng một tập nhỏ được chấm ba lần.

Trên Mendeley, trung bình 50 mẫu Boolean và 33 mẫu Union chuyển sang cần rà. Nhóm cần rà này chứa nhiều mẫu dương hơn mẫu âm. Tất cả các nguồn đánh giá đều có mức giảm recall dưới 2 điểm phần trăm ở từng seed khi chỉ xem mức cao. Đây là kết quả quan sát trên các tập hiện có, chưa có xác nhận độc lập mới.

## Chất lượng điểm số

Điểm Brier càng nhỏ càng tốt. Trên Mendeley, chỉ số giảm từ 0,06178 xuống 0,05182. Trên SuperviZ25, chỉ số tăng từ 0,12363 lên 0,16468. Chất lượng ước lượng không ổn định giữa các nguồn. Không diễn giải ngưỡng 0,59 thành xác suất 59% một yêu cầu là tấn công.

## Phương pháp

V9 thêm một mô hình hồi quy logistic nhỏ trên hai điểm logit từ Char-CNN và Logistic Regression V8. Giữ nguyên các trọng số nền. Dùng cùng hệ số cho ba seed, mỗi nguồn có tổng trọng số bằng nhau. Điểm đầu ra không bảo đảm là xác suất tấn công ngoài thực tế vì tỷ lệ lớp và nguồn đã thay đổi.

- Một giá trị có điểm CNN dưới 0,15 không sinh cảnh báo.
- Với giá trị được V8 đánh dấu, nếu điểm kết hợp đạt 0,59 thì ưu tiên cao, còn lại chuyển sang cần rà.
- Đối với một yêu cầu nhiều trường, cùng một trường phải đạt cả hai điều kiện. Yêu cầu chỉ được đếm một lần, lấy mức cao nhất. Không tự động chặn.

Tách nhánh phát triển V8 lần nữa bằng hàm băm khóa nhóm với tiền tố riêng, giữ nguyên cách gom cấu trúc RbSQLi. Dùng 54.109 dòng để học hệ số và 56.017 dòng để chọn ngưỡng. V8 từng dùng nhánh phát triển này để chọn ngưỡng 0,15, nên đây là kết quả nghiên cứu tiếp nối. Các tập đánh giá cũ đã được xem, chưa dùng frozen.

Bổ sung phần eval của [WAF Data v2](https://huggingface.co/datasets/puyang2025/waf_data_v2/tree/b035dc17f875f1f732c10654709abed66a4e9742). Trong 240.560 dòng, chọn từ 192.253 dòng normal, chỉ giữ giá trị query phù hợp, loại yêu cầu có khóa đã thấy và gộp các bộ giá trị trùng. Còn 344 yêu cầu lành tính, chỉ dùng khi chọn ngưỡng để ước lượng báo nhầm. Chúng không đo được recall HTTP. Tập HTTP đánh giá riêng gồm 503 yêu cầu lành tính và 73 yêu cầu dương, cùng một số nguồn với dữ liệu phát triển.

Duyệt 101 ngưỡng từ 0 đến 1 với bước 0,01. Có 60 ngưỡng đáp ứng giới hạn giảm recall tối đa 2 điểm phần trăm so với V8 trên từng nguồn phát triển có hai lớp và từng seed. Chọn tỷ lệ báo nhầm ưu tiên cao trung bình thấp nhất trên bốn nguồn, nếu hòa ưu tiên giảm recall ít hơn rồi chọn ngưỡng thấp hơn. Điều kiện này không ràng buộc tập đánh giá.

## Tái lập

Sau khi đã chạy V8, lưu eval.parquet từ phiên bản WAF Data v2 nêu trên vào data/raw/waf_v2_eval.parquet. Chạy lần lượt từ thư mục dự án.

```powershell
python scripts/109_v9_scores.py
python scripts/110_http_dev.py
python scripts/111_select_v9.py
python scripts/112_evaluate_v9.py
```

Điểm trung gian nằm ở data/processed/v9. [Kiểm kê HTTP](v9_http_dev.json) · [Hệ số và ngưỡng](v9_selection.json) · [Kết quả chi tiết](v9_evaluation.json).
