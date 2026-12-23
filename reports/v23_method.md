# V23 — kiểm tra nhãn và giảm trọng số các khuôn lặp

Ngày 23/12/2026. Giữ V13 làm mốc nghiên cứu. Chưa triển khai hoặc chấm frozen.

## Chất lượng dữ liệu

182.727 dòng train có 182.671 khóa group_key, không có khóa mang hai nhãn. Khuôn shape tổng quát hơn khóa này. Trong 41.981 dòng tinh chỉnh V22, riêng ViWiki có 7.050/12.000 dòng thuộc cùng khuôn. Các dòng có thể có nghĩa khác nhau nên không xóa theo khuôn.

V13 cảnh báo trên 209/427 mẫu âm SQLIA, 13/2.396 mẫu âm Kaggle, 44/12.000 mẫu âm RbSQLi và 19/12.000 mẫu ViWiki. Không có trường hợp chiều ngược lại trong tập tinh chỉnh. Đây là tín hiệu bất đồng trong mẫu, chưa phải bằng chứng nhãn sai hay ước lượng báo nhầm khi triển khai. Ưu tiên rà soát SQLIA trước khi thay đổi nhãn hay tiếp tục dùng điểm V13 làm tín hiệu hướng dẫn.

## Thiết kế

Dùng cùng 41.981 dòng, điểm giáo viên V13, seed 42, khởi tạo V21 epoch 3, cách tính loss và hai epoch như nhánh kết hợp V22. Trong từng cặp nguồn và nhãn, nhân trọng số với tần suất khuôn mũ âm rồi chuẩn hóa về cùng tổng như V22. Thử số mũ 0,25, 0,5 và 1. Không huấn luyện trên tám nguồn khảo sát HTTP.

| Số mũ | Epoch chọn | Phát hiện / 151 | Báo nhầm / 344 |
|---|---:|---:|---:|
| 0,25 (mild) | 1 | 77 | 13 |
| 0,5 (sqrt) | 2 | 77 | 13 |
| 1 (equal) | 2 | 74 | 13 |

Chọn theo số phát hiện với tối đa 13 báo nhầm, sau đó ít báo nhầm và epoch sớm. Khóa mild trước khi khảo sát. Kết quả phát triển bằng V22.

## Đối chiếu trên cùng yêu cầu

| Nguồn | SQLi V13 | SQLi V22 | SQLi V23 | Báo nhầm V13 / V22 / V23 | Số mẫu âm |
|---|---:|---:|---:|---:|---:|
| HTTP cũ | 53/73 | 43/73 | 44/73 | 19 / 22 / 20 | 503 |
| ECML | 264/292 | 211/292 | 209/292 | 368 / 158 / 169 | 3.165 |
| dataset-v2 | 110/112 | 102/112 | 103/112 | 0 / 0 / 0 | 55 |
| dataset-web-attack | 4/6 | 1/6 | 1/6 | — | 0 |
| llm-dataset | 6/6 | 6/6 | 6/6 | 17 / 12 / 12 | 69 |
| ModSec-WP | 5.307/5.308 | 4.688/5.308 | 4.687/5.308 | 7 / 0 / 0 | 53 |
| MicroData validation | 14/21 | 14/21 | 14/21 | — | 0 |
| WAMM | 325/392 | 276/392 | 280/392 | 11 / 0 / 0 | 113 |

V23 tăng phát hiện trên ba nguồn, giảm trên hai nguồn và bằng trên ba nguồn so với V22. Trên ModSec-WP, tìm thêm 17 nhưng mất 18 phát hiện cũ. Trên ECML, thêm 12 báo nhầm và loại được một. Xem v23_http.json để tra từng cấu hình, số đếm theo độ dài và khoảng tin cậy 95% từ 2.000 lượt bootstrap theo khuôn. Chỉ một seed và các nguồn đã xem nhiều lần. Không đủ bằng chứng về cải thiện nhất quán.

Đo tuần tự trên 576 yêu cầu HTTP cũ, hai luồng CPU sau 20 lượt làm nóng, xoay thứ tự mô hình. Trung vị V13, V22, V23 lần lượt 9,32, 2,23 và 2,15 ms. P95 tương ứng 17,56, 3,99 và 4,10 ms. V23 đạt khoảng 427 yêu cầu/giây. Không tính phân tích HTTP, mạng hoặc nạp tệp. Chênh lệch nhỏ giữa V22 và V23 không đủ để kết luận về tốc độ.

## Tái lập

Sau V22, chạy scripts/150_train_v23.py, scripts/151_evaluate_v23.py và scripts/152_v23_disagreements.py bằng Python trong .venv. Giữ dữ liệu và sáu checkpoint cục bộ. Đối chiếu lại số đếm V13 và V22 với v22_http.json trước khi lưu kết quả.
