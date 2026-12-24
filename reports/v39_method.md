# V39 – Đo suy luận khi nhiều yêu cầu đến đồng thời

Ngày 24/12/2026. Thử nghiệm cục bộ trên CPU với hai bộ kết hợp V31 và V31b đã tối ưu ở V38. Mỗi yêu cầu nhận hai kết quả và chỉ được tính một lần vào thông lượng. Giữ nguyên trọng số và ngưỡng, không huấn luyện hoặc mở frozen. Chưa tích hợp vào ứng dụng.

## Cách xử lý

BatchWorker trong src/sqliguard/batch39.py dùng một luồng suy luận, lấy tối đa 16 yêu cầu đang có sẵn mỗi lượt, không đặt thời gian chờ gom lô. Hàng đợi chứa tối đa 64 yêu cầu chưa lấy. Khi đầy, bên gọi nhận queue.Full. Không tự quyết định cho qua hoặc chặn khi có lỗi.

Mỗi lô chỉ chấm một lần cho từng chuỗi giống hệt nhau. Không lưu nội dung vào bộ nhớ đệm giữa các lô. Sau khi tính sáu điểm nền, khôi phục thứ tự trường và lấy giá trị lớn nhất theo từng yêu cầu cho từng cột. Chạy hai bộ cây V38 trên cùng sáu điểm. Kết quả được chuyển về đúng bên gọi qua Future. Các kiểm thử bao gồm trường trùng, cách ly điểm giữa yêu cầu, thứ tự trả kết quả, hàng đợi đầy và phục hồi sau lỗi.

## Cách đo

Sau V38 chạy scripts/193_benchmark_v39.py và chạy lại với --repeat. Mỗi mức dùng đủ 576 yêu cầu HTTP cũ đã tách trường, khởi động thêm 10 lượt. Mỗi luồng gửi yêu cầu tiếp theo khi nhận xong kết quả trước. P95 và P99 gồm thời gian chờ, xử lý và nhận kết quả. Không bao gồm mạng, phân tích HTTP hoặc nạp trọng số. Bản trực tiếp cũng trả cả hai kết quả trên cùng điểm nền. Không so tốc độ trực tiếp với phép đo V38 chỉ dùng một bộ kết hợp mỗi lượt.

Máy có 8 CPU logic. Đặt torch và các thư viện số qua threadpoolctl ở mức 2 luồng. Đây là cấu hình từng thư viện. Cột CPU là tổng thời gian CPU người dùng và hệ thống của cả tiến trình chia cho thời gian thực, bao gồm luồng gửi, xử lý và đo. RAM là RSS lớn nhất quan sát được của tiến trình, lấy mẫu mỗi 20 ms cùng đầu và cuối lượt. Các mức chạy nối tiếp trong cùng tiến trình nên RSS có thể gồm bộ nhớ đã cấp phát ở lượt trước.

## Lượt đầu, seed 42

| Chế độ | Luồng gửi | Lô TB | Yêu cầu/giây | P50 ms | P95 ms | P99 ms | CPU tương đương số lõi | RSS đỉnh MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Trực tiếp | 1 | 1 | 50,3 | 16,5 | 41,7 | 61,4 | 2,83 | 517,7 |
| V39 | 1 | 1 | 67,0 | 13,7 | 23,3 | 30,0 | 2,93 | 519,5 |
| V39 | 4 | 2,01 | 92,7 | 41,1 | 59,5 | 71,8 | 2,98 | 550,4 |
| V39 | 8 | 4 | 140,0 | 54,6 | 79,7 | 86,6 | 2,94 | 564,4 |
| V39 | 16 | 8 | 154,8 | 98,1 | 183,3 | 193,0 | 2,74 | 577,9 |
| V39 | 32 | 16 | 233,9 | 131,9 | 182,7 | 203,9 | 2,98 | 589,0 |

Ở mức 1 luồng gửi không có lợi ích gom lô giữa các yêu cầu. Chênh lệch với đối chứng có thể chịu ảnh hưởng của tải máy, thứ tự chạy và việc loại trùng trong từng yêu cầu. Xem v39_benchmark.json.

## Lặp lại và lựa chọn

| Luồng gửi | Seed | Yêu cầu/giây | P95 ms | CPU tương đương số lõi | RSS đỉnh MiB |
|---|---:|---:|---:|---:|---:|
| 8 | 43 | 119,2 | 100,2 | 2,91 | 579,2 |
| 8 | 44 | 127,4 | 86,2 | 2,80 | 589,4 |
| 32 | 43 | 233,4 | 184,1 | 2,98 | 559,8 |
| 32 | 44 | 230,9 | 186,1 | 2,96 | 601,6 |

Xem v39_repeat.json. Đề xuất thử tiếp ở mức 8 luồng gửi vì cả ba lượt đều vượt 100 yêu cầu/giây với P95 thấp hơn mức 32. Thông lượng trung vị theo ba lần đo đạt 127,4 và 233,4 yêu cầu/giây tương ứng. Không xem các kết quả ngắn hạn là cam kết về tốc độ dịch vụ.

Cả 9 lượt V39 đều cho điểm cuối giống bản trực tiếp và quyết định giống bản tham chiếu trên cùng 576 yêu cầu. Tổng cộng 5.184 lượt yêu cầu và 10.368 quyết định, có lặp dữ liệu. Không suy ra độ chính xác trên nguồn mới. Chưa kiểm tra tải kéo dài, nhiều tiến trình, lưu lượng đột biến hoặc thời gian xử lý ngoài bước suy luận.
