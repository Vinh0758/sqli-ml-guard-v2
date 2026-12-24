# V37 – So sánh các mô hình phát hiện SQLi

Ngày 24/12/2026. Đề xuất V31 làm ứng viên kiểm định cuối theo F1 trung bình và tỷ lệ báo nhầm, V31b làm phương án đối chiếu khi coi trọng Recall. V29 là phương án gọn về thời gian suy luận. Chưa thay đổi mô hình đang dùng, chưa chấm frozen.

## Cách so sánh

V37 chỉ đánh giá, không huấn luyện phiên bản mới. Chọn 15 mốc có thể tái lập từ cùng bộ điểm và trường đầu vào. V13 là mốc tham chiếu, V22 và V23 là các mạng đơn, V26 dùng quy tắc bất đồng, V27 cộng hàng rà soát, V28 và V30–V36 dùng bộ kết hợp, V29 là SVM. Không xếp hạng các biến thể trung gian thiếu bộ điểm tương ứng trong quy trình này. Dựng lại V28 từ dev theo seed cũ, kiểm tra ngưỡng và số phát hiện. Giữ nguyên các ngưỡng đã công bố của các mô hình khác.

Đối chiếu số phát hiện và báo nhầm với báo cáo cũ trên cùng tám nguồn. Tính Precision, Recall, F1 và tỷ lệ báo nhầm (FPR) riêng cho từng nguồn đủ hai lớp rồi lấy trung bình cộng trên HTTP, ECML, VYY, LLM19, ModSecurity và WAMM. Mỗi nguồn có cùng trọng số dù quy mô khác nhau. F1 là trung bình các F1 theo nguồn. Không suy ra F1 từ hai cột Precision và Recall trung bình. Web19 và Micro chỉ có mẫu dương nên chỉ báo cáo Recall riêng. Không gộp các tập này để ước lượng lưu lượng thực tế. Giá trị trống trong CSV nghĩa là không đánh giá chỉ số đó.

Tính V27 và V32 theo tất cả yêu cầu được cảnh báo hoặc đề nghị rà soát. Trên tám nguồn này, V32 gộp cả hai mức cho kết quả bằng V30, mức ưu tiên riêng bằng V31b. Hàng priority trong v37_quality.csv là mức ưu tiên V32. Đo chi phí V32 một lần cho cả hai mức.

## Độ nhạy của lựa chọn

Khi lần lượt bỏ một trong sáu nguồn đủ hai lớp và tính lại F1 trung bình, V31 vẫn đứng đầu cả sáu lần. Đây là phép tính lại trên cùng dự đoán, không học lại mô hình. Các nguồn đã được xem trong nhiều vòng phát triển nên thứ hạng chỉ phục vụ lựa chọn ứng viên. Chênh lệch điểm không chứng minh ưu thế trên hệ thống thực tế.

| Nguồn | Dương / âm | V31 phát hiện / báo nhầm | V31b phát hiện / báo nhầm |
|---|---:|---:|---:|
| HTTP | 73 / 503 | 63 / 16 | 65 / 16 |
| ECML | 292 / 3165 | 254 / 213 | 265 / 294 |
| WAMM | 392 / 113 | 311 / 0 | 321 / 1 |
| ModSecurity | 5308 / 53 | 5221 / 0 | 5278 / 4 |

V31 bỏ sót 10/73 SQLi trên HTTP và 81/392 trên WAMM. V31b giảm còn 8 và 71. Trên ECML, V31b phát hiện thêm 11 và tăng 81 báo nhầm. V33 có Recall trung bình cao nhất nhưng báo nhầm 970/3165 trên ECML. Cần cân nhắc hậu quả bỏ sót và năng lực xử lý cảnh báo trước khi quyết định vận hành.

## Chi phí và tái lập

Chạy scripts/188_benchmark_v37.py, scripts/189_compare_v37.py và scripts/190_summary_v37.py sau các bước V36 trong .venv có đủ trọng số và dữ liệu cục bộ. Chạy phép đo tốc độ riêng trên CPU với hai luồng, 10 lượt khởi động và 144 yêu cầu lấy không hoàn lại từ 576 yêu cầu HTTP, seed 42. Thứ tự phiên bản được xáo trộn ở mỗi lượt. Mỗi mô hình tính lại các điểm nền cần thiết từ trường đầu vào, không tái sử dụng kết quả mô hình khác. So sánh từng quyết định với kết quả xử lý theo lô. Thời gian không gồm tải trọng số, phân tích HTTP hay mạng. Tốc độ tuần tự bằng 1.000 chia cho thời gian trung bình tính bằng ms. Chi phí có thể thay đổi theo máy và tải hệ thống.

MiB là tổng kích thước tệp trọng số cần thiết, mỗi tệp phụ thuộc chỉ tính một lần trong một phiên bản. V27 tính cả V23 dù có thể bỏ qua khi suy luận. Không tính mã, thư viện, cấu hình JSON hay bộ nhớ làm việc. Các tệp v37_quality.json và v37_quality.csv chứa ma trận nhầm lẫn theo nguồn, v37_speed.json lưu chi phí và số quyết định lệch, v37_summary.csv lưu kết quả tổng hợp cùng sáu lần bỏ từng nguồn.

## Bảng tổng hợp

Bốn cột chất lượng tính theo phần trăm. FPR, độ trễ và dung lượng thấp hơn là tốt hơn.

| Phiên bản | Precision | Recall | F1 | FPR | MiB | Trung vị ms | P95 ms | Yêu cầu/giây |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v31 | 78.61 | 91.68 | 81.93 | 4.07 | 17.446 | 48.863 | 84.117 | 19.215 |
| v31b | 75.92 | 93.37 | 80.19 | 7.47 | 17.470 | 46.830 | 78.514 | 19.723 |
| v28 | 74.91 | 91.49 | 78.40 | 7.17 | 11.380 | 47.764 | 73.877 | 19.868 |
| v34 | 73.40 | 93.53 | 78.17 | 9.37 | 16.879 | 47.685 | 76.844 | 19.485 |
| v36 | 73.53 | 93.33 | 78.14 | 9.33 | 16.944 | 48.278 | 71.808 | 19.470 |
| v35 | 72.97 | 93.53 | 77.75 | 9.69 | 16.893 | 48.704 | 75.822 | 19.219 |
| v27 | 73.10 | 91.91 | 77.33 | 10.52 | 10.375 | 11.277 | 19.570 | 82.690 |
| v29 | 71.40 | 92.68 | 77.25 | 13.09 | 6.001 | 1.817 | 3.920 | 460.709 |
| v30 | 71.91 | 93.98 | 77.23 | 10.59 | 17.288 | 48.739 | 74.119 | 19.562 |
| v32 | 71.91 | 93.98 | 77.23 | 10.59 | 18.383 | 78.838 | 119.684 | 11.833 |
| v13 | 73.01 | 90.69 | 76.66 | 10.50 | 2.264 | 6.622 | 12.560 | 131.815 |
| v26 | 71.38 | 91.86 | 75.05 | 10.94 | 10.375 | 13.591 | 25.005 | 67.582 |
| v23 | 76.23 | 80.59 | 74.93 | 4.45 | 0.054 | 1.773 | 3.390 | 354.903 |
| v22 | 76.11 | 80.16 | 74.65 | 4.46 | 0.054 | 1.839 | 3.204 | 489.580 |
| v33 | 67.57 | 94.43 | 72.76 | 14.20 | 17.391 | 47.521 | 78.072 | 19.577 |

Cả 2.160 quyết định đo trực tiếp khớp kết quả theo lô. V22 có tốc độ tuần tự cao nhất trong lần đo này nhưng Recall trung bình chỉ đạt 80,16%. V29 đạt gần 461 yêu cầu/giây với Recall 92,68%, đi kèm FPR 13,09%. V31 có FPR thấp nhất trong bảng nhưng P95 đạt 84,12 ms. Cần đo lại trên máy đích nếu có yêu cầu về độ trễ.
