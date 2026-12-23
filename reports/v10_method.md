# V10 · Xếp ưu tiên theo giá trị đầu vào HTTP

**V10 cải thiện mức ưu tiên cao trên tập HTTP cũ, nhưng tăng lượng việc cần rà nếu giữ cả hai mức.** Đây là ứng viên nghiên cứu. Không bật chặn tự động, không thay đổi dịch vụ hoặc tiện ích.

## Kết quả trên 576 yêu cầu HTTP

Mỗi ô là trung bình ba seed và khoảng tin cậy bootstrap 95% trong ngoặc. Có 73 yêu cầu nhãn SQLi và 503 yêu cầu nhãn lành tính. FPR là tỷ lệ báo nhầm trên lớp âm. Các cột chênh lệch tính theo điểm phần trăm.

| Chỉ số | V9 | V10 | V10 trừ V9 |
|---|---:|---:|---:|
| Phát hiện mức cao | 61,64% (48,00–75,36) | 71,23% (58,02–84,07) | +9,59 (1,33–18,31) |
| FPR mức cao | 7,42% (4,98–10,43) | 3,98% (2,45–5,73) | −3,45 (−6,52 đến −0,75) |
| Phát hiện cả hai mức | 62,56% (48,63–75,85) | 80,82% (70,59–91,04) | +18,26 (9,39–27,70) |
| FPR cả hai mức | 12,72% (9,07–17,08) | 17,03% (13,52–21,43) | +4,31 (−0,52 đến 9,06) |

Chỉ xét ưu tiên cao, V10 phát hiện đúng 52 yêu cầu mỗi lượt, báo nhầm 22, 19 và 19. Nếu rà cả hai mức, phát hiện 59 yêu cầu nhưng báo nhầm 88, 83 và 86. Khoảng tin cậy của mức tăng FPR cả hai mức chứa 0. Chưa đủ cơ sở khẳng định mức tăng này ổn định.

### Phân tích lỗi

Cả 14 trường hợp bỏ sót ở mỗi lượt đều thuộc MicroData. So với V9, mỗi lượt phát hiện thêm 14–15 yêu cầu dương của nguồn này nhưng mất một yêu cầu từng phát hiện. Cả hai phiên bản đều phát hiện bảy yêu cầu dương WAF-Bench. Trong 14 mẫu lành tính WAF-Bench, V10 báo nhầm bốn, V9 báo nhầm một. WAF Data v2 đóng góp 486 trong 503 yêu cầu âm nên chi phối số cảnh báo nhầm.

Trên 773 tham số HttpParamsDataset chỉ có nhãn dương, V9 phát hiện trung bình 93,83% (91,99–95,50), V10 phát hiện 100% (100–100). Bootstrap suy biến do không có lỗi quan sát. Kết quả này không đo được báo nhầm và không chứng minh khả năng phát hiện tuyệt đối.

Bootstrap theo cặp 2.000 lần, seed 42, lấy lại mẫu theo nhóm cấu trúc trong từng lớp, giữ nguyên mọi seed của một nhóm. Tập HTTP có 67 nhóm dương, 312 nhóm âm. Tập tham số có 639 nhóm. Khoảng này phản ánh biến thiên lấy mẫu trong tập hiện có, không phản ánh toàn bộ sai lệch giữa các nguồn.

## Cách chọn V10

Giữ nguyên trọng số CNN và LR của V8. Chọn trọng số và hai ngưỡng riêng cho HTTP. Không huấn luyện lại mạng. Trong 560.000 dòng train của [MicroData](https://huggingface.co/datasets/neuroX3/MicroData/tree/6428f0c213737478aee09300c9566741dc6ec13a), chỉ xét nhãn sqli hoặc benign, bỏ nguồn ai-waf-dataset, yêu cầu không có đúng một giá trị query hoặc JSON trong phạm vi, khóa trùng hoặc mâu thuẫn. Sau lọc còn 151 dương, không còn âm. Bổ sung 344 âm từ phần eval WAF Data v2 của V9.

Mỗi nhãn phát triển đến từ một nguồn khác nhau. Hai nguồn cũng hiện diện trong tập HTTP đánh giá cũ. Loại trùng khóa không loại được thiên lệch nguồn hoặc mọi hình thức trùng cấu trúc. Không dùng nhãn suy rộng cho lưu lượng thực. Không dùng kết quả này làm điểm kiểm thử cuối.

Trộn điểm logit trên từng trường với 21 trọng số. Với mỗi trọng số, chọn ngưỡng thấp nhất trên lưới 0,001–1 thỏa giới hạn 12 báo nhầm trên 100 mẫu âm cho cả hai mức và 5 trên 100 cho mức cao ở từng seed phát triển. Tối đa hóa số dương phát hiện ở cả hai mức rồi tới mức cao, sau đó ưu tiên ít báo nhầm. Kết quả là trọng số LR 0,95 và CNN 0,05, ngưỡng 0,012 và 0,016. Đây là điểm xếp hạng, không diễn giải thành xác suất tấn công. Khác với V9, V10 có thể thêm hoặc bỏ cảnh báo. Giới hạn cho cả hai mức không giữ được khi chuyển sang tập đánh giá.

## Kiểm thử cuối đang chuẩn bị

Chưa chấm dữ liệu frozen. Không sử dụng dữ liệu này để chọn mô hình.

- [Phần tiếng Việt F4](f4_vi_manifest.json) có 300 câu lành tính do AI hỗ trợ tạo từ 25 mẫu câu và 12 chủ đề. Các câu cùng mẫu có tương quan. Đã chọn ngẫu nhiên 30 dòng để sinh viên rà theo PROTOCOL.md, lưu ở data/interim/f4_vi_review.csv. Chưa có kết quả rà tay.
- [Phần HTTP âm bổ sung](http_normal_manifest.json) dùng [Legitimate Requests Dataset của open-appsec, Apache 2.0](https://github.com/openappsec/waf-comparison-project#legitimate-data-set). Chọn cố định 16 tệp JSON theo kích thước và thứ tự mã băm tên tệp. Từ 13.326 bản ghi, chỉ giữ 160 yêu cầu GET có query phù hợp và khóa chưa thấy. Phần này lưu chỉ mục và mã băm, không lưu nguyên yêu cầu hoặc phát lại lưu lượng. Nguồn ghi nhận hoạt động duyệt các website thực theo kịch bản. Việc lọc thiên về tệp nhỏ và bỏ nhiều giá trị phổ biến nên chưa đại diện cho lưu lượng triển khai.
- Cả hai chỉ có lớp âm. Không thay thế phần dương F1–F3 hoặc phần CSIC trong quy ước. Chưa có đủ nhãn SQLi riêng của CSIC để dùng nhãn bất thường làm nhãn dương. Chưa có kết quả độc lập trên bộ biến đổi mới. Khi đánh giá cuối, ghi phiên bản mô hình, commit và thời điểm theo PROTOCOL.md.

## Tái lập

Sau V9, lưu sáu tệp data/train/train-00000.parquet đến train-00005.parquet của phiên bản MicroData ở trên tại data/raw/micro_train0.parquet đến micro_train5.parquet. Chạy tuần tự từ thư mục dự án.

```powershell
python scripts/113_http_v10.py
python scripts/114_select_v10.py
python scripts/115_evaluate_v10.py
python scripts/116_prepare_f4.py
python scripts/117_http_holdout.py
```

Bước 117 cần mạng để đọc một phần kho công khai. Hai bước cuối dừng nếu nội dung khóa trước bị thay đổi. [Kiểm kê phát triển](v10_http_dev.json) · [Cấu hình](v10_selection.json) · [Chi tiết kết quả và bootstrap](v10_evaluation.json).
