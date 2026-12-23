# Khảo sát MicroData validation ngày 23/12/2026

Tải [hai tệp validation](https://huggingface.co/datasets/neuroX3/MicroData/tree/6428f0c213737478aee09300c9566741dc6ec13a/data/validation) theo thứ tự 00000 và 00001 thành data/raw/micro_val0.parquet và micro_val1.parquet. Chạy scripts/123_micro_validation.py sau V13. Xem SHA-256 và khoảng tin cậy trong micro_validation.json.

Trong 120.000 dòng, xét 3.335 SQLi và 71.953 benign. Loại 20.979 dòng từ AI-WAF, 10.769 dòng ngoài phạm vi và 43.517 dòng trùng ít nhất một giá trị chuẩn hóa với chỉ mục cũ hoặc dữ liệu bổ sung. Gom 23 dòng còn lại thành 21 nhóm yêu cầu SQLi thuộc 19 khuôn. V13 phát hiện 14 và bỏ sót 7. Bootstrap theo khuôn 2.000 lần, seed 42. Không còn nhóm âm để đo báo nhầm. Nhãn cấp yêu cầu có thể đến từ phần ngoài query và JSON. MicroData cũng được dùng trong phát triển, không coi đây là kiểm thử độc lập. Không thêm vào train, chỉnh ngưỡng hoặc chấm frozen.

[AI-WAF](https://huggingface.co/datasets/notesbymuneeb/ai-waf-dataset) có SHA-256 giống hệt http_waf.parquet của V3. [Adaption](https://huggingface.co/datasets/quanatarabharath17/adaption-web-security-threat-detection) có 1.000 cặp prompt và completion, thiếu cột nhãn SQLi trực tiếp. Không nhập hai nguồn này.
