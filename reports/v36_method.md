# V36 – Bổ sung truy vấn HTTP bình thường từ OJS

Ngày 24/12/2026. V36 giảm báo nhầm trên một số nguồn nhưng mất một phát hiện trên HTTP và một trên WAMM. Giữ phiên bản này để nghiên cứu. Chưa triển khai hoặc mở frozen.

## Nguồn và tách dữ liệu

Tải nginx_access_train_v1_full.csv từ [Open Journal Systems Web Attack Access Log Dataset, Zenodo 22661482](https://zenodo.org/records/22661482) thành data/raw/ojs36.csv. Đây là nhật ký của môi trường OJS có kiểm soát. Sau V35 chạy các script 185, 186 và 187 theo thứ tự trong .venv.

Script 185 kiểm tra SHA-256 và chỉ đọc uri, label, flow_label để chọn dữ liệu. Trong 11.032 dòng, giữ 6.500 dòng có cả hai nhãn normal. Loại 4.153 dòng thiếu giá trị truy vấn phù hợp hoặc vượt giới hạn, 1.741 dòng có ít nhất một khóa trùng dữ liệu cũ và 316 dòng lặp. Đã đối chiếu với chỉ mục V35 gồm cả MWAD và AIWAF normal. Xem v36_http.json.

Gom các yêu cầu có chung bất kỳ khóa giá trị chuẩn hóa nào vào cùng thành phần liên thông. Có 290 nhóm còn lại và 290 thành phần. Dùng GroupShuffleSplit với seed 42, giữ 203 nhóm bổ sung và 87 nhóm kiểm tra. Tách theo giá trị, chưa tách theo phiên hoặc kịch bản. Các mẫu kiểm tra OJS cùng nguồn với mẫu bổ sung, không dùng để suy ra hiệu quả trên dịch vụ khác.

## Huấn luyện

Học lại bộ kết hợp Extra Trees từ sáu điểm nền. Giữ cấu hình V35 và trọng số nhóm với số mũ 0,25 trên phần dev dùng học. Bổ sung 203 nhóm OJS âm vào phần học mỗi lần chia với trọng số cố định từng mẫu. Chỉ dùng 495 yêu cầu dev để đo ngoài từng phần và tính giới hạn 6 báo nhầm trên 344 âm như V35. Không dùng 87 nhóm kiểm tra hoặc khảo sát cũ để chọn ngưỡng.

| Trọng số OJS | Phát hiện trên 151 dương qua ba cách chia | Báo nhầm | Số yêu cầu đổi quyết định |
|---|---|---|---:|
| 0, đối chứng V35 | 114, 115, 115 | 5, 6, 6 | 9 |
| 0,05 | 114, 113, 114 | 5, 4, 6 | 6 |
| 0,10 | 114, 113, 113 | 5, 4, 6 | 5 |
| 0,25 | 114, 113, 113 | 4, 4, 6 | 5 |
| 0,50 | 114, 113, 113 | 5, 6, 5 | 5 |
| 1,00 | 112, 112, 113 | 6, 6, 6 | 5 |

Đối chứng tái lập V35. Chọn trong năm cấu hình bổ sung theo thứ tự ưu tiên của V34 gồm số phát hiện thấp nhất cao hơn, mức báo nhầm cao nhất thấp hơn, ít quyết định thay đổi hơn rồi tổng phát hiện lớn hơn. Ba mức 0,10, 0,25 và 0,50 đồng hạng, chọn mức nhỏ nhất theo thứ tự thử. Ngưỡng 0,323616. Kết quả thấp nhất 113 so với 114 của đối chứng. Xem v36_training.json.

## Đánh giá ngoài phần chọn ngưỡng

Mỗi ô ghi phát hiện SQLi / báo nhầm. Dấu gạch ngang chỉ lớp không có trong mẫu. Xem v36_results.json để đối chiếu từng thay đổi.

| Nguồn | Dương / âm | V35 | V36 |
|---|---:|---:|---:|
| OJS giữ riêng | — / 87 | — / 3 | — / 0 |
| AIWAF tổng hợp | — / 226 | — / 26 | — / 24 |
| HTTP | 73 / 503 | 64 / 22 | 63 / 20 |
| ECML | 292 / 3165 | 269 / 397 | 270 / 387 |
| WAMM | 392 / 113 | 324 / 4 | 323 / 4 |
| ModSecurity | 5308 / 53 | 5288 / 5 | 5292 / 5 |
| VYY | 112 / 55 | 111 / 2 | 111 / 2 |
| LLM19 | 6 / 69 | 6 / 17 | 6 / 16 |
| Micro | 21 / — | 15 / — | 15 / — |
| Web19 | 6 / — | 4 / — | 4 / — |

ECML có 26 báo nhầm được loại và 16 báo nhầm mới. AIWAF vẫn có 24/226 báo nhầm (10,62%). Không thấy báo nhầm trong 87 nhóm OJS chưa đủ để kết luận tỷ lệ thực bằng 0. Các khảo sát cũ đã được xem nhiều vòng. Riêng MWAD, mã 0 có 4 → 3 cảnh báo trên 63 nhóm và mã 1 có 1 → 1 trên một nhóm. Chưa xác minh ánh xạ mã nên không tính recall. Dữ liệu gốc, điểm từng mẫu và mô hình chỉ lưu cục bộ.
