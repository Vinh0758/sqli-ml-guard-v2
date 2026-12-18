# Quy ước đánh giá (đọc trước khi làm bất cứ thí nghiệm nào)

Mục đích: tránh kết quả lạc quan do tinh chỉnh trên chính tập dùng để đo (góp ý của GVHD).

## Các loại tập dữ liệu

| Loại | Dùng để | Được xem lỗi chi tiết? |
|---|---|---|
| train / val (nội bộ) | Huấn luyện, chọn siêu tham số, chọn ngưỡng | Có |
| dev (tinh chỉnh) | Phát hiện điểm yếu, viết khuôn tăng cường | Có |
| frozen F1 | HTTP CSIC 2010 (phần SQLi và request bình thường) | **Không**, chỉ xem số tổng |
| frozen F2 | Danh sách payload công khai khác nguồn với train (ví dụ SecLists) | **Không** |
| frozen F3 | Lưu lượng sqlmap với bộ tamper khóa trước, khác bộ tamper dùng ở dev | **Không** |
| frozen F4 | Câu bình thường (tự viết/sinh, không dùng khi huấn luyện) + request bình thường CSIC | **Không** |
| gold | 200–300 mẫu gán tay loại tấn công | Dùng để đo nhãn loại |

## Quy tắc

1. Tập frozen chỉ chạy **một lần** cho mỗi phiên bản mô hình cuối, ghi kết quả vào `reports/frozen_results.csv` kèm ngày giờ và mã commit.
2. Nếu xem lỗi chi tiết của một tập frozen để sửa mô hình, tập đó **thành tập dev**; phải thay bằng tập frozen mới và ghi vào `NOTES.md`.
3. Dữ liệu tăng cường chỉ sinh từ khuôn cú pháp tự viết, chỉ thêm vào train, **không** chép từ payload của bất kỳ tập dev/frozen nào.
4. Chia train/test theo **nhóm** (che chữ số), loại trùng sau chuẩn hóa; kiểm tra số nhóm giao nhau bằng 0.
5. Mọi bản vá viết sau khi thấy lỗi phải ghi vào `NOTES.md` (ngày, lỗi, bản vá) và được đo lại trên bộ tamper **chưa dùng**.
6. Báo cáo mọi tỉ lệ kèm khoảng tin cậy bootstrap 95%.

## Khai báo nguồn dữ liệu do AI hỗ trợ

Một số tập (câu bình thường, nhãn loại tấn công) được sinh hoặc gán với sự hỗ trợ của công cụ AI vì sinh viên không có thời gian tự làm.
Hệ quả: các tập này kém độc lập hơn. Phải ghi rõ trong báo cáo, tách số liệu của các tập này, và sinh viên tự rà ngẫu nhiên ít nhất 10% mẫu để xác nhận.

## Lưu ý an toàn

Chỉ thử tấn công trên lab 127.0.0.1 của chính bạn. Không đưa dữ liệu cá nhân thật vào bộ dữ liệu.
