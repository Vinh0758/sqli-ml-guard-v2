# V35 – Kiểm tra nhãn và giảm ảnh hưởng của nhóm lặp

Ngày 24/12/2026. V35 chưa cải thiện kết quả khảo sát so với V34. Giữ nguyên hệ thống hiện tại. Chỉ thử nghiệm ngoại tuyến, không mở frozen.

## Kiểm tra dữ liệu

Script 183 kiểm tra SHA-256 của tập nền V8. Trong 182.727 dòng, không thấy trùng chuỗi gốc hoặc chuỗi sau chuẩn hóa. Khi che chữ số bằng group_key, còn 182.671 khóa, nhóm lớn nhất có 8 dòng, không có khóa mang hai nhãn. Phép kiểm tra này không phát hiện được nhãn sai ở mẫu đơn lẻ hay cả nhóm cùng bị gắn nhãn sai.

Tập dev huấn luyện bộ kết hợp có 495 yêu cầu, 337 nhóm cấu trúc, nhóm lớn nhất có 35 yêu cầu. Hai nhóm chứa cả hai nhãn, tổng cộng 22 yêu cầu. Cùng cấu trúc có thể khác nội dung và ý nghĩa nên giữ nguyên nhãn, giữ cả nhóm trong cùng phần chia. Chưa xác minh thủ công từng trường hợp.

## Huấn luyện

Sau script 181, chạy scripts/183_train_v35.py. Giữ sáu điểm đầu vào, Extra Trees 256 cây, độ sâu 6, tối thiểu 5 mẫu mỗi lá. Chỉ học lại bộ kết hợp. Trong mỗi phần huấn luyện, đếm số mẫu n cùng nhóm và cùng lớp. Trọng số ban đầu là n mũ âm p. Chuẩn hóa lại để tổng trọng số mỗi lớp bằng số mẫu của lớp đó. Không dùng tần suất thuộc phần giữ lại.

Giữ ba cách chia năm phần của V34, tối đa 6 báo nhầm trên 344 mẫu âm mỗi cách chia và khi học lại. Chọn theo số phát hiện thấp nhất, sau đó ít báo nhầm nhất ở lần tệ nhất, ít yêu cầu đổi quyết định, rồi tổng phát hiện cao hơn. Đối chứng p bằng 0 tái lập V34. Xem v35_training.json.

| p | Phát hiện trên 151 mẫu dương | Báo nhầm | Yêu cầu đổi quyết định giữa các lần chia |
|---|---|---|---:|
| 0 | 113, 115, 115 | 6, 5, 6 | 11 |
| 0,25 | 114, 115, 115 | 5, 6, 6 | 9 |
| 0,5 | 114, 115, 114 | 4, 6, 6 | 9 |
| 0,75 | 114, 114, 114 | 4, 6, 6 | 10 |
| 1 | 114, 115, 114 | 3, 6, 6 | 9 |

Chốt p bằng 0,25 và ngưỡng 0,346207 trước khảo sát. Tập dev tham gia chọn cấu hình.

## So sánh ngoài dev

Chạy scripts/184_evaluate_v35.py. Mỗi ô ghi số phát hiện SQLi / báo nhầm. Dấu gạch ngang chỉ nguồn không có mẫu âm. Tệp v35_results.json ghi từng thay đổi theo lớp.

| Nguồn | Dương / âm | V34 | V35 |
|---|---:|---:|---:|
| HTTP | 73 / 503 | 64 / 21 | 64 / 22 |
| ECML | 292 / 3165 | 269 / 388 | 269 / 397 |
| WAMM | 392 / 113 | 324 / 4 | 324 / 4 |
| ModSecurity | 5308 / 53 | 5288 / 5 | 5288 / 5 |
| VYY | 112 / 55 | 111 / 2 | 111 / 2 |
| LLM19 | 6 / 69 | 6 / 16 | 6 / 17 |
| Micro | 21 / — | 16 / — | 15 / — |
| Web19 | 6 / — | 4 / — | 4 / — |

Trên ECML, V35 loại 12 báo nhầm nhưng thêm 21. Trên HTTP, loại 2 nhưng thêm 3. Không có lợi ích ròng về số phát hiện trên tám nguồn. Các khảo sát này đã được xem nhiều lần.

## Hai nguồn bổ sung

Chỉ đọc nhãn và URL. Dùng bộ lọc script 172 sau khi đối chiếu chỉ mục cũ, CLINC và truy vấn Golang. Loại yêu cầu nếu bất kỳ giá trị nào trùng khóa đã biết. Gộp theo bộ khóa tham số đã chuẩn hóa. Đối chiếu AIWAF với cả MWAD. Chính sách này có thể loại nhiều truy vấn chứa giá trị phổ biến và gây lệch phân bố. Hai nguồn đều giữ ngoài huấn luyện.

- [MWAD, Zenodo 21372615](https://zenodo.org/records/21372615), lưu HTTP_URI_requests.csv thành data/raw/mwad35.csv. Từ 1.000 dòng, 310 ngoài phạm vi hoặc thiếu giá trị, 578 trùng chỉ mục, 48 lặp. Còn 64 nhóm. Mã 0 có 63 nhóm, V34 cảnh báo 3 và V35 cảnh báo 4. Mã 1 chỉ có một nhóm, cả hai cùng cảnh báo. Mô tả nguồn nêu 500 mẫu mỗi lớp trong môi trường kiểm soát. Chưa xác minh trực tiếp ánh xạ mã nhãn từ tài liệu tác giả. Không suy ra recall từ một nhóm hay công bố accuracy chung.
- [AIWAF, Zenodo 24837897](https://zenodo.org/records/24837897), lưu aiwaf_synthetic_dataset.csv thành data/raw/aiwaf35.csv. Chỉ dùng 10.000 dòng normal tổng hợp vì anomalous gộp nhiều loại tấn công. Loại 7.998 dòng thiếu giá trị phù hợp, 1.764 dòng trùng chỉ mục và 12 lần lặp. Hai mô hình cùng báo nhầm 26/226 nhóm (11,50%). Đây là tỷ lệ trên nhóm truy vấn tổng hợp sau lọc, không phải ước lượng lưu lượng thực.

Không đưa tệp dữ liệu gốc, điểm từng mẫu hay mô hình lên GitHub.
