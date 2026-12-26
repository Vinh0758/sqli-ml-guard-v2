# Nhật ký quyết định

| Ngày | Quyết định | Lý do |
|---|---|---|
| 2026-12-18 | Làm lại hoàn toàn từ đầu (repo sqli-guard-v2) | Chốt cùng sinh viên; bản cũ chỉ để đối chiếu |
| 2026-12-18 | Mô hình Mức 3: Char-CNN đa nhiệm + cascade + giải thích | Sinh viên chọn; thứ tự cắt khi trễ: occlusion, gán nhãn trên web, extension |
| 2026-12-18 | Web FastAPI + HTML/JS, kèm extension Chrome | Sinh viên chọn |
| 2026-12-18 | Vị trí kiểm tra: query và JSON body; header/cookie/path nếu còn thời gian | Khớp đề cương đã nộp |
| 2026-12-18 | Dữ liệu câu bình thường và nhãn loại do AI hỗ trợ | Sinh viên không có thời gian; phải khai báo và rà 10% |
| 2026-12-19 | Chia Kaggle theo nhóm, train 80%, validation 20%, seed 42 | Sinh viên chọn. Chờ rà tay trước khi ghi tập chính thức. |
| 2026-12-19 | Bổ sung kiểm tra nhãn mâu thuẫn trước khi chia | Bước 10 giữ dòng đầu khi loại trùng, che mất nhãn khác của s và n. Bước 11 hiển thị cả hai số đếm, giữ nguyên nhãn và trạng thái cách ly. |
| 2026-12-19 | Đã duyệt chuyển 11 mẫu Kaggle sang cách ly theo đề xuất AI | 83 cách ly, 4 loại, 3.794 giữ nguyên. Đã ghi train/val. |
| 2026-12-19 | Giữ riêng [Mendeley V1](https://doi.org/10.17632/sx84kj3xfz.1) của Ibrahim và Alyasiri, CC BY 4.0 | [Mục 4.1](https://fjiece.atu.edu.iq/index.php/fjiece/article/download/209/123/596) ghi nhận hai nguồn Kaggle. Chưa có frozen để kiểm tra giao nhóm. 9.015 mẫu Normal bắt đầu bằng SELECT. |
| 2026-12-19 | Đối chứng nội bộ Kaggle | Cả 160 mẫu SQLi validation đều qua bộ lọc cấu trúc, chỉ 12/599 mẫu thường qua. Có thiên lệch chọn mẫu. Chưa chốt mô hình triển khai. |
| 2026-12-19 | Khảo sát riêng Zenodo 17178461 và Lazada babies_toys | Đã xem dự đoán nên không dùng làm frozen. Xem reports/external_sources.md. |
| 2026-12-19 | Rà 464 mẫu Zenodo bằng quy tắc do AI hỗ trợ | Chưa xác minh nhãn thủ công. Tách 47 mẫu rà ngẫu nhiên, giữ ngoài train và frozen. Không sửa mô hình theo nhóm này. |
| 2026-12-19 | Thử nghiệm Char-CNN đa nhiệm đầu tiên, cấu hình trong README | Cùng tập Kaggle với bước 30. Char-CNN báo nhầm 3, bỏ sót 1. SVM bỏ sót 1 mẫu khác. Chưa đủ căn cứ chọn cascade. Không dùng frozen hoặc Gold. |
| 2026-12-19 | So sánh ba khoảng chuyển tầng LR sang CNN trên validation | Khoảng 0,2–0,8 chuyển 59 mẫu, có cùng số lỗi với SVM. Chưa thấy lợi thế tốc độ so với CNN chạy riêng. Giữ nguyên cấu hình API và frozen. |
| 2026-12-19 | XAI cho quyết định nhị phân Cascade 0,2–0,8 | Đối chiếu 759 mẫu validation. Câu hỏi minh họa SELECT là gì? bị cảnh báo. Chưa chỉnh mô hình hoặc ngưỡng theo ví dụ này. |
| 2026-12-22 | Chốt hướng B và A. SQLi Guard tích hợp được vào nhiều ứng dụng, có cửa hàng demo riêng. Tiện ích Chrome dành cho quản trị viên. | Middleware chạy trên máy chủ, người dùng thông thường không cần cài tiện ích. Demo chạy monitor. Chưa bật chặn thực tế. |
| 2026-12-22 | Chốt C. Hỗ trợ middleware và reverse proxy cố định trên loopback, dùng chung PostgreSQL và Dashboard chỉ đọc | Đã thử GET và JSON qua hai đường ở chế độ monitor. Chưa kiểm thử ứng dụng ngoài FastAPI. Tiện ích Chrome sẽ có quyền riêng. |
| 2026-12-22 | Đánh giá mở rộng V1 trên 96.527 mẫu sau lọc | 759 validation nội bộ, 36.822 đối chiếu nhãn Mendeley, 464 Zenodo và 58.482 Lazada khảo sát. Không đổi trọng số, ngưỡng hoặc tập frozen. |
| 2026-12-22 | Huấn luyện V2 riêng với RbSQLi và tiêu đề Wikipedia tiếng Việt | Bổ sung train và tách khuôn đánh giá theo lựa chọn của sinh viên. Đã khai báo nhãn yếu và phần AI hỗ trợ trong reports/v2_method.md. Chưa rà tay đủ, chưa triển khai V2, giữ nguyên frozen. |
| 2026-12-22 | V3 thử 40 khoảng chuyển tầng trên phần phát triển của ba nguồn, chọn 0,01–0,90 | Giảm bỏ sót Mendeley nhưng tăng cảnh báo trên HTTP bình thường và tăng độ trễ. Chỉ dùng nghiên cứu. Không đổi dịch vụ hoặc chạy frozen. |
| 2026-12-23 | V10 nghiên cứu hai ngưỡng HTTP sau khi thấy V9 bỏ sót trên tập cũ | Chọn bằng MicroData train và WAF Data v2 eval. Đánh giá cũ là khảo sát. Đã khóa phần âm F4 và chỉ mục HTTP bổ sung, chưa chấm frozen hoặc bộ biến đổi mới. Không đổi dịch vụ. Xem reports/v10_method.md. |
| 2026-12-23 | V11 thử 10 mô hình kết hợp và khảo sát ModSec-WP. V12 thử bổ sung cảnh báo sau đánh giá V11. | Giữ V10 nghiên cứu HTTP. V12 không đạt giới hạn báo nhầm khi tăng phát hiện. Không đổi dịch vụ hoặc chấm frozen. Xem reports/v11_method.md. |
| 2026-12-23 | V13 thử hiệu chỉnh đơn điệu sau V12, khảo sát UIT-ViQuAD và Banking77. | Giữ ở mức nghiên cứu. Không chấm frozen, không đổi dịch vụ. Xem reports/v13_method.md. |
| 2026-12-23 | V14 giữ nguyên số cảnh báo cao trên Amazon Nhật. V15 thử nới ngưỡng chuyển rà soát. | V15 hạ ưu tiên một số SQLi. Giữ V13 làm mốc, không triển khai. Xem reports/v14_v15_method.md. |
| 2026-12-23 | V16 thử MLP sau V15. Mở rộng tiêu chí Mendeley và thêm điều kiện giảm điểm sau khi xem kết quả phát triển. | Giảm 22 báo nhầm ECML nhưng mất 1 phát hiện ModSec-WP và 3 Mendeley. Giữ V13 làm mốc. Xem reports/v16_method.md. |
| 2026-12-23 | Thử V17 và V18, sau đó hạ sàn điểm trên tập phát triển. | V18 ngưỡng thấp tăng phát hiện nhưng tăng báo nhầm ECML. Giữ V13. Xem reports/v17_v18_method.md. |
| 2026-12-23 | V19 kết hợp V16 và V18, thử thêm khoảng cách 0,1 sau khi thấy ngưỡng sát mẫu âm phát triển. | Hai nguồn bổ sung không tăng phát hiện. Báo nhầm tăng trên ECML. Giữ V13. Xem reports/v19_method.md. |
| 2026-12-23 | Huấn luyện Transformer nhẹ V20 và đo trên CPU. | Suy luận nhanh hơn nhưng giảm số phát hiện ở cả bảy nguồn. Giữ V13 làm mốc. Xem reports/v20_method.md. |
| 2026-12-23 | V21 thêm nhánh CNN cục bộ và mở rộng lên 256 byte. | Cải thiện so với V20 trên 5/7 nguồn nhưng mất nhiều phát hiện ModSec-WP. Giữ V13 làm mốc, không triển khai. Xem reports/v21_method.md. |
| 2026-12-23 | V22 so sánh bốn cách tinh chỉnh V21, khảo sát thêm WAMM. | Kết hợp cân bằng và học từ V13 thắng trên dev nhưng giảm phát hiện so với V13 ở nhiều nguồn. Không đổi dịch vụ hoặc chấm frozen. Xem reports/v22_method.md. |
| 2026-12-23 | V23 giảm trọng số khuôn lặp và kiểm tra bất đồng nhãn trong tập tinh chỉnh. | V13 cảnh báo 209/427 mẫu âm SQLIA. Không tự đổi nhãn. V23 chưa cải thiện nhất quán. Giữ V13 làm mốc. Xem reports/v23_method.md. |
| 2026-12-23 | V24 kiểm tra 209 mẫu âm SQLIA bằng đối chứng ngẫu nhiên và phân tích cú pháp ngoại tuyến. | Không xóa hay đổi nhãn. Chưa thấy lợi ích nhất quán. Giữ V13 làm mốc. Xem reports/v24_method.md. |
| 2026-12-23 | V25 hiệu chỉnh theo vai trò trường HTTP. Phần train mới sau lọc chỉ còn dương nên dùng riêng cho khảo sát. | Chỉ tìm kiếm đủ hai lớp. Giảm báo nhầm nhưng mất phát hiện. Giữ V13, không thay đổi dịch vụ. Xem reports/v25_method.md. |
| 2026-12-23 | V26 học cách xử lý bất đồng trên năm điểm. Sau khi xem ECML thử hàng rà soát bổ sung ở ngưỡng 0,9. | Độ tin cậy phụ thuộc nguồn. Giữ V13 làm mốc, không triển khai. Xem reports/v26_method.md. |
| 2026-12-23 | V27 tối ưu hàng rà soát, kiểm tra 14.028 quyết định và khảo sát 2.224 bình luận UIT-ViSFD. | Giữ V13, chưa tự động chặn. Xem reports/v27_method.md. |
| 2026-12-23 | V28 thử Extra Trees trên năm điểm, khảo sát 3.165 câu UIT-VSFC. | Giữ V27 do V28 giảm phát hiện trên WAMM và ModSecurity. Xem reports/v28_method.md. |
| 2026-12-23 | V29 huấn luyện lại SVM TF-IDF trên 182.727 mẫu và khảo sát 54 mẫu SQLi mới sau lọc. | Giữ V27, xem reports/v29_method.md. |
| 2026-12-23 | V30 kết hợp sáu điểm, khảo sát 1.441 nhóm URL mới. | HTTP cải thiện so với V29, ECML tăng báo nhầm. Xem reports/v30_method.md. |
| 2026-12-23 | V31 và V31b bổ sung CLINC150. V31b giữ 65 phát hiện HTTP, giảm báo nhầm từ 26 xuống 16. | Giảm phát hiện trên ECML, WAMM và ModSecurity. Xem reports/v31_method.md. |
| 2026-12-23 | V32 phân hai mức từ V30 và V31b. | Gộp hai mức trùng V30 trên tám khảo sát. Chưa có nguồn HTTP độc lập mới phù hợp. Xem reports/v32_method.md. |
| 2026-12-24 | V33 bổ sung bốn tỷ lệ ký tự, phân tích nhóm lỗi chung và lọc Zenodo 17538452. | Không triển khai vì tăng báo nhầm ECML, xem reports/v33_method.md. |
| 2026-12-24 | V34 thử năm cấu hình giới hạn độ sâu trên ba cách chia nhóm. | Giảm báo nhầm HTTP và ECML, mất bốn phát hiện WAMM so với V30. Xem reports/v34_method.md. |
| 2026-12-24 | V35 kiểm tra nhãn, cân bằng nhóm và khảo sát MWAD, AIWAF. | Không thay mô hình vì báo nhầm tăng trên HTTP và ECML. Xem reports/v35_method.md. |
| 2026-12-24 | V36 bổ sung 203 nhóm OJS, giữ 87 nhóm để kiểm tra. | Giảm báo nhầm OJS, AIWAF, HTTP và ECML nhưng mất phát hiện trên HTTP và WAMM. Xem reports/v36_method.md. |
| 2026-12-24 | V37 so sánh 15 phiên bản trên 8 nguồn và đo 2.160 quyết định. | Đề xuất V31 cho kiểm định cuối, đối chiếu V31b. Chưa mở frozen. Xem reports/v37_method.md. |
| 2026-12-24 | V38 tăng tốc V31 và V31b khoảng 3 lần, khớp điểm trên 10.545 yêu cầu và 449 chuỗi SQL riêng. | Thử nghiệm ngoại tuyến. Xem reports/v38_method.md. |
| 2026-12-24 | V39 đo hai mô hình đồng thời trên 576 yêu cầu HTTP, trung vị 127,4 yêu cầu/giây ở 8 luồng gửi. | Không đổi quyết định. Thử nghiệm ngoại tuyến, xem reports/v39_method.md. |
| 2026-12-24 | V40 đối chiếu 153 cặp tập, bootstrap ghép cặp 5.000 lượt cho V31 và V31b. | 376 khóa kaggle_val đã dùng trong V13. Giữ riêng frozen. Xem reports/v40_method.md. |
| 2026-12-25 | V41 kiểm kê 182.727 mẫu, chuẩn bị 240 phiếu rà nhóm và báo cáo Word V1–V40. | Chưa chấm tập kiểm định cuối. Xem reports/v41_method.md. |
| 2026-12-26 | V42 thử Random Forest trên sáu điểm của V31. Phát hiện thêm 31, báo nhầm thêm 73 trên tám nguồn. | Giữ V31, xem reports/v42_method.md. |
| 2026-12-26 | V43 thử thêm 9.561 mẫu nhãn tạm vào mô hình văn bản, giữ 2.280 mẫu riêng. | Chưa thay V31. Xem reports/v43_method.md. |
