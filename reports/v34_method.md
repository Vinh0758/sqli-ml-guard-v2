# V34 – Giới hạn độ sâu cây và kiểm tra độ ổn định

Ngày 24/12/2026. V34 giảm báo nhầm ở một số nguồn nhưng chưa cho thấy khả năng tổng quát tốt hơn một cách nhất quán. Giữ nguyên hệ thống hiện tại. Chưa triển khai hoặc mở frozen.

## Huấn luyện và lựa chọn

Sau script 177, chạy scripts/181_train_v34.py rồi scripts/182_evaluate_v34.py. Dùng sáu điểm nền V30. Bỏ các tỷ lệ ký tự của V33 vì kết quả ECML ở vòng trước. Vì quyết định này dựa trên một khảo sát đã xem, kết quả vòng này chỉ có giá trị thăm dò.

Học Extra Trees 256 cây, seed 42, trên 495 yêu cầu dev. Giữ cách chia năm phần theo nhóm cũ và bổ sung hai cách chia StratifiedGroupKFold với seed 43 và 44. Mỗi nhóm chỉ nằm trong một phần của từng cách chia. Chọn một ngưỡng chung đủ chặt để tối đa 6/344 báo nhầm trên mỗi bộ dự đoán ngoài từng phần và trên dự đoán sau khi học lại toàn bộ dev.

Chọn trong năm cấu hình có giới hạn độ sâu theo số phát hiện thấp nhất qua ba lần chia, ưu tiên số này cao hơn. Khi bằng nhau ưu tiên ít báo nhầm ở lần tệ nhất, ít quyết định thay đổi, rồi tổng phát hiện cao. V30 với ngưỡng xác định lại là đối chứng riêng. Số đổi là số yêu cầu có kết luận khác nhau giữa các lần chia. Xem v34_training.json.

| Độ sâu | Mẫu tối thiểu mỗi lá | Phát hiện trên 151 mẫu SQLi | Báo nhầm | Số đổi |
|---|---:|---|---|---:|
| Không giới hạn | 5 | 113, 114, 115 | 5, 6, 6 | 8 |
| 4 | 5 | 112, 113, 115 | 6, 5, 6 | 7 |
| 6 | 5 | 113, 115, 115 | 6, 5, 6 | 11 |
| 6 | 10 | 112, 113, 113 | 5, 6, 6 | 8 |
| 8 | 10 | 112, 112, 113 | 4, 6, 5 | 4 |
| 8 | 15 | 112, 111, 112 | 5, 6, 6 | 7 |

V34 chọn độ sâu 6, tối thiểu 5 mẫu mỗi lá, ngưỡng 0,355044. Cấu hình này ngang đối chứng ở lần chia thấp nhất nhưng đổi quyết định trên 11 yêu cầu so với 8 của đối chứng. Chưa có bằng chứng giảm học quá khớp. Chia lại dev chỉ kiểm tra độ nhạy với nhóm trong dev, không thay thế đánh giá trên nguồn mới.

## Kết quả khảo sát

Mỗi ô ghi số SQLi phát hiện / số báo nhầm. Dấu gạch ngang chỉ nguồn không có mẫu âm. Đối chứng dùng V30 với ngưỡng 0,382372 theo ba cách chia.

| Nguồn | Dương / âm | V30 | Đối chứng | V33 | V34 |
|---|---:|---:|---:|---:|---:|
| HTTP | 73 / 503 | 65 / 26 | 65 / 26 | 68 / 36 | 64 / 21 |
| ECML | 292 / 3165 | 270 / 427 | 270 / 407 | 272 / 970 | 269 / 388 |
| WAMM | 392 / 113 | 328 / 4 | 328 / 4 | 322 / 2 | 324 / 4 |
| ModSecurity | 5308 / 53 | 5286 / 5 | 5285 / 5 | 5208 / 4 | 5288 / 5 |
| VYY | 112 / 55 | 111 / 4 | 111 / 3 | 112 / 5 | 111 / 2 |
| Web19 | 6 / — | 4 / — | 4 / — | 5 / — | 4 / — |
| LLM19 | 6 / 69 | 6 / 17 | 6 / 16 | 6 / 20 | 6 / 16 |
| Micro | 21 / — | 17 / — | 17 / — | 19 / — | 16 / — |

Trên ECML, chỉ thay ngưỡng V30 đã giảm 20 báo nhầm. V34 giảm thêm 19 và bỏ sót thêm một mẫu SQLi. Trên WAMM, V34 mất bốn phát hiện so với V30 và giữ nguyên số báo nhầm. Trên ModSecurity, V34 phát hiện thêm hai mẫu ở cùng số báo nhầm.

## Độ bất định

So sánh ghép cặp theo nhóm cấu trúc trong từng lớp và nguồn, lấy mẫu lại 2.000 lần với seed 42. Khoảng phân vị 95% của chênh lệch tỷ lệ báo nhầm V34 trừ V30 là từ −2,08 đến −0,19 điểm phần trăm trên HTTP và từ −1,66 đến −0,79 trên ECML. Chênh lệch recall trên WAMM từ −2,24 đến −0,21 điểm phần trăm. Các khoảng chỉ phản ánh biến thiên nhóm trong mẫu với mô hình cố định, chưa điều chỉnh cho nhiều phép so sánh hoặc lựa chọn qua nhiều vòng. Chi tiết trong v34_results.json, trường tp đo thay đổi recall và fp đo thay đổi tỷ lệ báo nhầm.
