# V32 – Phân hai mức cảnh báo SQLi

Ngày 23/12/2026. Chạy ngoại tuyến bằng scripts/176_audit_v32.py sau các bước V30 và V31b. Không huấn luyện lại, không mở frozen, chưa thay đổi ứng dụng. Kiểm tra SHA-256 mô hình và đối chiếu kết quả theo từng lớp với v31b_results.json.

## Quy tắc

Giữ ngưỡng đã chọn trên dev của V30 (0,377326) và V31b (0,396580), dùng giá trị đầy đủ trong v32_results.json. Cả hai cùng đạt ngưỡng thì ưu tiên kiểm tra. Chỉ một mô hình đạt thì đưa vào nhóm rà soát bổ sung. Cả hai dưới ngưỡng thì không cảnh báo. Hai mô hình dùng chung sáu đầu vào nên đồng thuận vẫn có thể sai. Không tự động chặn.

## Kết quả theo yêu cầu

Hai cột cảnh báo ghi số SQLi / số mẫu bình thường. Dấu gạch ngang chỉ nguồn thiếu âm. Cột cuối ghi số SQLi không được mô hình nào cảnh báo.

| Nguồn | Dương / âm | Ưu tiên | Rà soát bổ sung | Bỏ sót |
|---|---:|---:|---:|---:|
| HTTP | 73 / 503 | 65 / 16 | 0 / 10 | 8 |
| ECML | 292 / 3165 | 265 / 294 | 5 / 133 | 22 |
| VYY | 112 / 55 | 111 / 2 | 0 / 2 | 1 |
| WEB19 | 6 / — | 4 / — | 0 / — | 2 |
| LLM19 | 6 / 69 | 6 / 14 | 0 / 3 | 0 |
| ModSecurity | 5308 / 53 | 5278 / 4 | 8 / 1 | 22 |
| Micro | 21 / — | 17 / — | 0 / — | 4 |
| WAMM | 392 / 113 | 321 / 1 | 7 / 3 | 64 |

Trên tám khảo sát này, V31b chỉ cảnh báo các yêu cầu V30 đã cảnh báo. Nhóm ưu tiên trùng với V31b. Gộp cả hai mức tái hiện V30. Phân tầng giúp xác định thứ tự kiểm tra, chưa cải thiện tổng số phát hiện hay báo nhầm. ECML cần rà 138 yêu cầu để tìm thêm 5 SQLi. ModSecurity có 8 SQLi trong 9 yêu cầu bổ sung nhưng tập này có rất ít mẫu âm. Không ngoại suy tỷ lệ này sang lưu lượng thực.

CLINC có 26 câu ưu tiên và 14 câu rà soát trên 5.481 câu kiểm tra. CLINC không có nhãn SQLi. Các tập đã được dùng khảo sát qua nhiều vòng.

## Tìm nguồn HTTP độc lập

- [SecureAI-SE](https://huggingface.co/datasets/SecureAI-SE/http-attack-requests/blob/9ada662402e0620cc4e3bd32b2cc3c2025bb3804/README.md) và [Richhh1267](https://huggingface.co/datasets/Richhh1267/http-attack-requests) mô tả sử dụng yêu cầu gốc CSIC 2010. Loại theo PROTOCOL.md vì CSIC dành cho đánh giá cuối.
- [Electric Sheep Africa](https://huggingface.co/datasets/electricsheepafrica/africa-web-attack-dataset/tree/23ff43680528902f200358813b1a13fc1df9c3b7) có 10.000 dòng gồm 960 SQLi và 5.000 dòng mã none. Kiểm tra lược đồ 117 cột cho thấy thiếu chuỗi giá trị truy vấn hoặc JSON. Không chấm điểm từ các cột mô tả hay nhãn.
- [YangYang-Research](https://huggingface.co/datasets/YangYang-Research/web-attack-detection) mô tả nhãn nhị phân cho nhiều loại tấn công, chưa xác minh được lớp SQLi riêng.

Chưa có nguồn HTTP độc lập mới đủ điều kiện trong vòng này. Cần đánh giá trên dữ liệu có giá trị tham số, nhãn SQLi riêng và mẫu bình thường trước khi quyết định triển khai.
