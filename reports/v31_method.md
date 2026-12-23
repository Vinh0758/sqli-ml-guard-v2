# V31 và V31b – Giảm báo nhầm bằng câu hỏi người dùng

Ngày 23/12/2026. Thử nghiệm ngoại tuyến. Giữ nguyên V13 và hàng rà soát V27. Không mở frozen.

## Dữ liệu và cách tái lập

Sau V30, chạy lần lượt scripts/173_cache_v31.py, scripts/174_clinc_v31.py và scripts/175_train_v31.py trong .venv. Script 173 kiểm tra nhãn, nhóm cấu trúc và số phát hiện, báo nhầm của V30 trước khi lưu sáu điểm mỗi yêu cầu cục bộ.

Dùng [CLINC150](https://github.com/clinc/oos-eval/tree/828f8093932c8fe6ca7936c3d2e52903b1c523de), lưu data/data_full.json thành data/raw/clinc150.json. Kiểm tra SHA-256, lọc trùng group_key với chỉ mục cũ, dữ liệu nền và khảo sát đến V30. Giữ khóa test và validation trước train. Còn 14.880/15.000 câu train, 4.482/4.500 câu test và 999/1.000 câu ngoài phạm vi test. Chỉ dùng train trong phạm vi để bổ sung. Đây là nhãn ý định. Giả định các câu bổ sung bình thường có thể gây nhiễu. Lọc khóa không bảo đảm độc lập ngữ nghĩa.

## Chọn mô hình

Giữ Extra Trees của V30, năm phần dev theo nhóm và seed 42. Trong mỗi lần học bổ sung cùng một tập câu ngoài dev. Nửa tập có điểm SVM V29 cao nhất trong train đã lọc, nửa còn lại lấy ngẫu nhiên không hoàn lại từ phần còn lại. Xét ngân sách 0–6 báo nhầm trên 344 mẫu âm dev. Mỗi ngưỡng phải thỏa ngân sách cả ngoài từng phần và khi học lại. Ưu tiên đạt 113 phát hiện như V30, sau đó ít báo nhầm hơn, nhiều phát hiện hơn rồi ít câu bổ sung hơn. Khi không đạt, ưu tiên gần 113 nhất.

V31 thử 64, 172, 344 và 688 câu với trọng số 1. Kết quả tốt nhất trên dev là 109/151 phát hiện và 2 báo nhầm với 64 câu. Sau khi xem kết quả V31, thử tiếp V31b với 64 câu và trọng số 0,1, 0,25 hoặc 0,5. Chọn 0,1 ở ngưỡng 0,39658 với 113 phát hiện và 4 báo nhầm. Các khảo sát đã xem nhiều lần, cần kiểm tra trên nguồn độc lập mới trước khi kết luận. Trong v31b_results.json khóa v31 biểu thị ứng viên V31b.

## Kết quả

Mỗi ô phiên bản ghi phát hiện SQLi / báo nhầm.

| Nguồn | Dương / âm | V30 | V31 | V31b |
|---|---:|---:|---:|---:|
| HTTP | 73 / 503 | 65 / 26 | 63 / 16 | 65 / 16 |
| ECML | 292 / 3165 | 270 / 427 | 254 / 213 | 265 / 294 |
| WAMM | 392 / 113 | 328 / 4 | 311 / 0 | 321 / 1 |
| ModSecurity | 5308 / 53 | 5286 / 5 | 5221 / 0 | 5278 / 4 |
| VYY | 112 / 55 | 111 / 4 | 111 / 0 | 111 / 2 |

Trên HTTP, V31b giữ đúng 65 phát hiện và loại 10 báo nhầm, giảm 38,5%. Vẫn bỏ sót 8/73 mẫu SQLi. Nếu giữ các tỷ lệ HTTP khi có 100 SQLi trên 100.000 yêu cầu, dự kiến 89 cảnh báo đúng và khoảng 3.178 báo nhầm. Đây là mô phỏng. So với V30, số phát hiện ròng giảm 5 ở ECML, 7 ở WAMM và 8 ở ModSecurity. Chưa dùng tự động chặn.

Trên 5.481 câu CLINC dành riêng để kiểm tra, V30 cảnh báo 40 lần, V31 cảnh báo 10 và V31b cảnh báo 26. Không thể xác định FPR từ nguồn thiếu nhãn SQLi. Các tệp v31_training.json và v31b_training.json lưu toàn bộ lựa chọn. Mô hình và điểm từng mẫu nằm cục bộ.
