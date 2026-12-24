# V40 – Độ tin cậy của kết quả V31 và V31b

Ngày 24/12/2026. Mốc mã nguồn trước kiểm tra là 36699b4. Đây là kết quả khảo sát trước kiểm định cuối. Giữ nguyên trọng số và ngưỡng đã lưu. Không chấm frozen, không thay mô hình đang dùng.

## Kết luận có thể đưa vào báo cáo

Trên sáu nguồn khảo sát có cả hai lớp, V31 đạt F1 trung bình 81,93% (khoảng tin cậy 95% từ 75,89% đến 89,82%). V31b đạt 80,19% (74,96% đến 87,52%). Theo so sánh ghép cặp, V31b tăng Recall 1,69 điểm phần trăm (0,99 đến 2,61) nhưng cũng tăng tỷ lệ báo nhầm 3,40 điểm (1,62 đến 7,98). V31 là ứng viên ưu tiên khi cân bằng F1 và chi phí báo nhầm. V31b phù hợp để đối chiếu khi chi phí bỏ sót cao.

F1 trung bình của V31 cao hơn 1,74 điểm phần trăm (0,18 đến 5,49). Tuy vậy, khi bỏ ECML hoặc LLM19 khỏi phép tính, khoảng tin cậy của chênh lệch chứa 0. Thứ hạng theo điểm ước lượng giữ nguyên, mức chắc chắn phụ thuộc thành phần nguồn. Không kết luận V31 vượt trội trên mọi dịch vụ. Trên HTTP, V31b phát hiện thêm 2 mẫu ở cùng 16 báo nhầm. Trên ECML, V31b phát hiện thêm 11 mẫu và báo nhầm thêm 81 mẫu.

Xem [bảng đầy đủ](v40_tables.md), [CSV các khoảng tin cậy](v40_intervals.csv) và [kết quả cùng mã băm mô hình](v40_intervals.json).

## Phương pháp

Chạy lần lượt scripts/194_overlap_v40.py, scripts/195_intervals_v40.py và scripts/196_tables_v40.py sau V39. Dùng V31 với ngưỡng 0,361461 và V31b với ngưỡng 0,396580, lấy đầy đủ chữ số từ báo cáo huấn luyện. Kiểm tra SHA-256 của hai bộ kết hợp trước khi nạp. Tính lại dự đoán trên sáu điểm đầu vào đã lưu và đối chiếu cả bốn ô ma trận nhầm lẫn với V37. Các số đếm khớp trên 10.168 yêu cầu thuộc tám nguồn.

Trong mỗi nguồn, lấy mẫu có hoàn lại các nhóm cấu trúc yêu cầu, giữ mọi thành viên trong nhóm và dùng chung lượt rút cho hai mô hình. Thực hiện 5.000 lượt với seed 42. Tính lại từng chỉ số từ các số đếm mỗi lượt. Lấy phân vị 2,5 và 97,5 cho từng ước lượng và hiệu V31b trừ V31. Trung bình macro dùng trọng số bằng nhau cho HTTP, ECML, VYY, LLM19, ModSecurity và WAMM. Web19 và Micro chỉ có lớp dương nên chỉ tính Recall riêng.

Khi chỉ số không xác định, bỏ lượt đó cho riêng chỉ số ấy. Mỗi ước lượng macro yêu cầu đủ sáu nguồn, không tự giảm mẫu số. Số lượt hợp lệ là 4.755 cho Precision và F1, 4.997 cho Recall, 4.757 cho tỷ lệ báo nhầm. Khoảng suy biến khi không quan sát lỗi không bảo đảm rủi ro thực bằng 0. Bootstrap này giữ cố định mô hình và danh sách nguồn, không đo biến thiên khi huấn luyện lại, sai nhãn hay tác động chọn ứng viên sau nhiều lần so sánh.

## Kiểm tra phân tách

Script 194 dựng lại các tập khóa group_key từ giá trị từng trường sau chuẩn hóa và che chữ số. Phạm vi gồm tập nền V7 dùng cho các mô hình nền, các phần học và tinh chỉnh của Kaggle, RbSQLi và Mendeley cho V13, 64 câu CLINC150 bổ sung, 495 yêu cầu dev, tệp kaggle_val.csv và tám nguồn khảo sát. Kiểm tra lại nhãn, mặt nạ chia nhóm V9 và thứ tự mã nhóm đã lưu cho từng nguồn. Đối với CLINC, dùng lại quy trình lọc, thứ tự và điểm SVM đã lưu, kiểm tra khớp lựa chọn 64 hàng của V31. Không lưu giá trị trường trong báo cáo.

- Trong 153 cặp giữa 18 tập, có hai cặp giao nhau. Tệp kaggle_val.csv có 739 khóa, trong đó 201 khóa thuộc kaggle_fit và 175 khóa thuộc kaggle_tune. Hai phần không trùng nhau, tổng là 376 khóa. Đây là việc dùng lại một phần validation ở bước V13. Không dùng toàn bộ kaggle_val.csv làm bằng chứng kiểm định độc lập cho các mô hình phụ thuộc V13.
- Trên tám nguồn khảo sát, số khóa giao với hợp các phần học và tinh chỉnh đều bằng 0. Giữa các nguồn khảo sát cũng không có khóa chung. Trong cả năm phần chia dev của V31, số nhóm cấu trúc chung giữa phần học và phần giữ lại đều bằng 0.
- Kết quả chỉ bao phủ các tệp, phép chuẩn hóa và nhóm đã kiểm tra. Không loại trừ biến thể gần nghĩa, nguồn gốc chung, nhãn suy diễn hoặc ảnh hưởng từ việc xem kết quả khảo sát nhiều lần. Không dùng kiểm tra khóa để chứng nhận không có mọi dạng rò rỉ.

Xem [ma trận giao khóa theo cặp](v40_overlap.json).

## Giới hạn trước kiểm định cuối

V31 và V31b đã được chọn sau nhiều vòng khảo sát. Dev dùng hai lớp từ hai nguồn khác nhau. CLINC150 có nhãn ý định và được giả định bình thường. RbSQLi có nhãn yếu và dữ liệu do AI hỗ trợ. WAMM có xử lý nhãn bằng AI. Kết quả từng nguồn được tách riêng trong bảng. Chưa xác nhận hoàn tất rà tay các phần có AI hỗ trợ theo PROTOCOL.md.

Thư mục frozen hiện có f4_vi_v1.jsonl và http_normal_v1.json. Chỉ kiểm kê tên tệp. Chưa xác nhận đầy đủ F1–F4 và gold, chưa có reports/frozen_results.csv tại thời điểm kiểm tra. Trước lượt chấm một lần, cần cố định danh mục nguồn và phiên bản, xác nhận nhãn cùng phân tách, chốt mô hình và ngưỡng, ghi thời điểm cùng mã commit theo PROTOCOL.md. Không dùng các bảng V40 làm số liệu frozen.
