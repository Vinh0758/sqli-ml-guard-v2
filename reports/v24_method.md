# V24 — kiểm tra bất đồng nhãn SQLIA bằng đối chứng

Ngày 23/12/2026. Chưa có cơ sở xóa hoặc đổi nhãn 209 mẫu. Giữ V13 làm mốc nghiên cứu, không thay đổi dịch vụ hoặc chấm frozen.

## Truy nguyên và cú pháp

Đối chiếu nguyên văn 427 mẫu âm thuộc nhóm sqlia trong tập tinh chỉnh với cả hai kho của bước 102. Mỗi mẫu khớp duy nhất với phần train của sqlia_cleaned_dataset_package.rar và mang nhãn 0. V13 cảnh báo 209 mẫu. Trong số đó 180 bắt đầu bằng một trong chín từ khóa SQL được kiểm tra. Độ dài trung vị là 140 ký tự, so với 93,5 ở 218 mẫu còn lại.

Kiểm tra ngoại tuyến bằng SQLGlot 26.33.0 theo thứ tự MySQL, PostgreSQL, T-SQL, SQLite. Chấp nhận khi bộ phân tích trả về đúng một cây thuộc các loại truy vấn, thêm, sửa, xóa hoặc định nghĩa dữ liệu được liệt kê trong script 155. Không chạy câu SQL. Có 154/209 mẫu cảnh báo và 101/218 mẫu không cảnh báo đạt tiêu chí. 55 mẫu cảnh báo còn lại chưa phân loại được theo tiêu chí này. Cú pháp không xác định ý định hay cách ứng dụng sử dụng đầu vào. Không coi bất đồng với mô hình là bằng chứng nhãn sai.

## Thiết kế

Dùng lại 41.981 dòng tinh chỉnh, điểm V13 và cấu hình kết hợp V22. Cùng khởi tạo V21 epoch 3, seed 42, thứ tự batch và hai epoch cho ba nhánh. Control giữ nguyên. Random đặt trọng số 0 cho 209 mẫu chọn ngẫu nhiên trong 427 mẫu âm SQLIA. Quarantine đặt trọng số 0 cho 209 trường hợp bất đồng. Hai nhánh sau phân bổ lại tổng trọng số âm SQLIA cho 218 mẫu còn lại. Chỉ loại ảnh hưởng trực tiếp trong tinh chỉnh. Mô hình nền và giáo viên từng học trên dữ liệu chứa các mẫu này.

Chọn epoch từng nhánh trên 151 dương và 344 âm phát triển với tối đa 13 báo nhầm. Control đạt 77/13 ở epoch 1, random đạt 77/13 ở epoch 2 và quarantine đạt 76/13 ở epoch 2 (phát hiện/báo nhầm). Control thắng theo quy tắc ưu tiên epoch sớm. V24 dưới đây chỉ nhánh thử nghiệm quarantine. Script 154 kiểm tra từng dự đoán control trùng V22.

## Khảo sát tám nguồn

Mỗi ô ghi số phát hiện SQLi / số báo nhầm. Dấu gạch ngang chỉ nguồn thiếu âm.

| Nguồn | V13 | Control V22 | Random | V24 |
|---|---:|---:|---:|---:|
| HTTP cũ | 53 / 19 | 43 / 22 | 43 / 23 | 44 / 23 |
| ECML | 264 / 368 | 211 / 158 | 233 / 248 | 232 / 251 |
| dataset-v2 | 110 / 0 | 102 / 0 | 105 / 0 | 104 / 0 |
| dataset-web-attack | 4 / — | 1 / — | 1 / — | 1 / — |
| llm-dataset | 6 / 17 | 6 / 12 | 6 / 15 | 6 / 15 |
| ModSec-WP | 5.307 / 7 | 4.688 / 0 | 4.878 / 0 | 4.856 / 0 |
| MicroData validation | 14 / — | 14 / — | 14 / — | 14 / — |
| WAMM | 325 / 11 | 276 / 0 | 285 / 0 | 286 / 0 |

V24 hơn random một phát hiện trên HTTP cũ và WAMM nhưng kém 22 trên ModSec-WP. ECML thêm 21 phát hiện và 93 báo nhầm so với control. Chưa thấy lợi ích nhất quán của chọn mẫu theo bất đồng. Chỉ một lần lấy mẫu ngẫu nhiên và các nguồn đã được khảo sát nhiều vòng. Xem v24_http.json để tra số đếm theo độ dài, thay đổi từng cặp và khoảng tin cậy 95% từ 2.000 lượt bootstrap theo khuôn.

## Nguồn ngoài và tái lập

Đã xem mô tả [Web Server Log Dataset](https://zenodo.org/records/20001206), [Anonymized HTTP Traffic Dataset](https://zenodo.org/records/23108590) và [apache-http-logs](https://github.com/ocatak/apache-http-logs). Chưa xác minh được nhãn SQLi và bình thường cấp yêu cầu phù hợp. Không nhập ba nguồn này.

Sau V23, chạy scripts/153_train_v24.py và scripts/154_evaluate_v24.py bằng Python trong .venv. Danh sách chỉ số dòng gốc lưu ở data/interim/v24_review_ids.csv, không gồm nội dung truy vấn. Để tái lập bước cú pháp tùy chọn, cài sqlglot==26.33.0 vào data/interim/v24_parser bằng pip install --target rồi chạy scripts/155_sqlia_syntax.py. Trọng số và danh sách rà soát chỉ lưu cục bộ.
