# V27 – Chi phí và giới hạn của hàng rà soát SQLi

Giữ V13 làm cảnh báo chính và V26 làm hàng rà soát bổ sung ở ngưỡng 0,9. Không huấn luyện lại, thay ngưỡng, mở tập frozen hay triển khai. Ngưỡng V26 mang tính thăm dò vì đã xem kết quả ECML.

## Tối ưu suy luận

Sau cảnh báo V13 có thể dừng. Nếu V13 âm, tính hai điểm V18 và V22. Khi trọng số V23 bằng 0, chỉ cần gọi V23 nếu điểm tổng đạt ngưỡng nhưng bốn mô hình đầu đều âm. Khi đó V23 có thể tạo bất đồng để chuyển sang rà soát. Nếu trọng số V23 khác 0, luôn tính nó sau V13 âm.

Chạy scripts/164_benchmark_v27.py với hai luồng CPU, seed 42, khởi động 20 lượt và luân phiên thứ tự. Trên 576 yêu cầu HTTP tuần tự, p95 giảm từ 21,15 xuống 17,29 ms và tốc độ tăng từ 83,19 lên 100,80 yêu cầu/giây. V13 riêng đạt 154,38. V27 bỏ qua V23 cả 576 lần. Đây là một lần đo suy luận cục bộ, chưa tính mạng hay tải đồng thời. Xem v27_speed.json.

Chạy scripts/165_v27_audit.py trên điểm đã lưu từ script 160. Cả 14.028 lượt trên 10 tập đều khớp ba quyết định của quy tắc đầy đủ. Con số này gồm cả dev và nguồn dùng cho huấn luyện, chỉ đo tính nhất quán.

## Lỗi cùng chiều

Cả năm cùng bỏ sót 51 mẫu WAMM thuộc 24 nhóm cấu trúc, riêng nhóm lớn nhất chiếm 28. HTTP có 13 mẫu thuộc 9 nhóm. ECML có 21 mẫu thuộc 17 nhóm và 5 cảnh báo nhầm đồng thuận. Điều chỉnh riêng ngưỡng bất đồng không sửa được các lỗi này. Ưu tiên rà nhãn theo nhóm, tìm ví dụ tương ứng từ nguồn huấn luyện độc lập và giữ nguyên dữ liệu khảo sát.

## Khi SQLi hiếm

v27_audit.json mô phỏng 0,01%, 0,1% và 1% trên 100.000 yêu cầu, riêng từng nguồn có đủ hai lớp ngoài dev. Nhân số dương giả định với recall và số âm với FPR của hàng gộp. Để trống precision khi chưa quan sát báo nhầm. Xem khoảng tin cậy từng tỷ lệ trong v26_review.json.

Nếu giữ recall 55/73 và FPR 19/503 của HTTP ở tỷ lệ SQLi 0,1%, dự kiến phát hiện 75, bỏ sót 25 và báo nhầm 3.774. Khoảng 1,96% cảnh báo đúng. Đây là kịch bản giả định, chưa đủ cơ sở tự động chặn.

## Bình luận tiếng Việt

Dùng [UIT-ViSFD](https://github.com/LuongPhan/UIT-ViSFD/tree/4b11ec2e4e97839600e6035b49d1645c79023354), lưu bản ZIP dữ liệu tại data/raw/visfd.zip theo SHA-256 trong scripts/166_visfd_v27.py. Chỉ đọc trường comment từ Test.csv. Lọc trùng theo group_key với chỉ mục cũ, cơ sở prior và các tập script 160. Giữ 2.224/2.224 bình luận, mỗi bình luận là một trường. V13 cảnh báo 1 lần (0,045%), rà soát bổ sung 0 lần. Xem v27_visfd.json. Không có nhãn SQLi, không dùng để đo FPR hay recall. Lọc khóa không loại trừ mọi tương đồng ngữ nghĩa.
