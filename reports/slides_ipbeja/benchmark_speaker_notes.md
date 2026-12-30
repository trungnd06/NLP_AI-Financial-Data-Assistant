# Lời dẫn phần benchmark trong bản PDF 32 trang

Áp dụng cho `AI_Financial_Assistant_LaTeX_INTER_v3_benchmark_updated.pdf`. Số trang dưới đây là thứ tự trang PDF; chân slide vẫn giữ số của bản trình bày gốc.

## Trang 14 — Thiết kế đánh giá theo kết quả thực thi

Bộ đánh giá gồm 120 mục: 90 mục cơ bản và 30 mục tổ hợp. Mỗi mục được thể hiện bằng bảy kiểu diễn đạt nên mỗi phương pháp có 840 đầu vào. Hai phương pháp dùng chung câu hỏi, đáp án chuẩn và snapshot dữ liệu.

Sau khi chạy đủ, bộ luật đúng 675 trên 840 lượt, tương ứng 80,4%; Gemini llm_full đúng 793 lượt, tương ứng 94,4%. Gemini trong phép đo này tự sinh mã Pandas. Kết quả được chấm theo cả hành động và giá trị thực thi, không chỉ dựa vào một câu trả lời nghe hợp lý.

840 đầu vào là các biến thể của 120 mục, không phải 840 câu hỏi độc lập. Đây là bộ phát triển/hiệu chỉnh đã biết.

## Trang 16 — Độ bền trước các biến thể tiếng Việt

Theo thứ tự câu gốc, không dấu, chữ thường, lỗi gõ, từ đệm, viết tắt và kiểu chat, Gemini đạt: 95,8%; 96,7%; 93,3%; 95,0%; 95,0%; 96,7%; 88,3%.

Bộ luật đạt 79,2–80,8% theo từng kiểu; Gemini đạt 88,3–96,7%. Chênh lệch là 9,2–16,7 điểm phần trăm. Nhóm kiểu chat thấp nhất ở Gemini, 106/120 đúng, cho thấy cách viết tự do vẫn gây lỗi nhận diện yêu cầu.

Tất cả bảy nhóm có đủ dự đoán từng câu; các con số hiện tại không sử dụng tỷ lệ tổng hợp từ máy khác. Không kết luận khác biệt có ý nghĩa thống kê chỉ từ các tỷ lệ này.

## Trang 17 — Phân tích theo độ phức tạp

Trang này tách điểm của 90 mục cơ bản và 30 mục tổ hợp ở cả bảy kiểu viết. Ở nhóm cơ bản, luật đạt 97,8–98,9%, còn Gemini đạt 88,9–97,8%. Luật có thể tốt hơn Gemini trong những câu đã được mô hình hóa rõ ràng.

Ở nhóm tổ hợp, luật đạt 23,3–26,7%, còn Gemini đạt 86,7–93,3%. Mức tăng tổng thể chủ yếu thể hiện khả năng xử lý các yêu cầu có nhiều điều kiện. Kết quả theo từng nhóm được tính trực tiếp từ by_level, không chọn lại câu theo đúng hoặc sai.

## Trang 18 — Phân tích theo họ tác vụ tổ hợp

Mỗi hàng là một họ tác vụ với ba mục và bảy kiểu viết, tức 21 lượt. Có 4/10 họ đạt 21/21: xu hướng nhiều chỉ tiêu theo năm, xếp hạng có điều kiện loại trừ, so sánh chỉ tiêu và truy xuất đồng thời nhiều chỉ tiêu.

Các họ biên bao hàm/đổi đơn vị, thống kê ngành, suy ra quý trước và chuỗi liên tiếp đạt 20/21. Phủ định trên hợp điều kiện đạt 14/21, còn logic AND/OR lồng nhau đạt 15/21. Đây là các giới hạn còn thấy rõ trong bộ đánh giá.

Màu hồng biểu thị đúng; chấm trống biểu thị sai. Mỗi chấm tương ứng một đầu vào thật có trong checkpoint. Tổng cộng trang này sử dụng đủ 210 lượt tổ hợp, không chỉ ba kiểu diễn đạt như bản trước.
