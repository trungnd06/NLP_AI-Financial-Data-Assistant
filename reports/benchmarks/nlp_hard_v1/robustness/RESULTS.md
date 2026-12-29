# Độ bền tiếng Việt trên benchmark khó

120 câu × 7 kiểu = 840 lượt, chỉ dùng rule_based; không gọi API. Gold và cách chấm của nlp_hard_v1 giữ nguyên.

| Kiểu biến đổi | Đúng / 120 | Tỷ lệ đúng | Câu có thay đổi chữ | Đúng→sai | Sai→đúng |
|---|---:|---:|---:|---:|---:|
| Câu gốc | 21/120 | 17.5% | 0 | 0 | 0 |
| Không dấu | 21/120 | 17.5% | 120 | 0 | 0 |
| Viết thường | 21/120 | 17.5% | 120 | 0 | 0 |
| Gõ sai chính tả | 20/120 | 16.7% | 117 | 1 | 0 |
| Thêm từ đệm | 21/120 | 17.5% | 120 | 0 | 0 |
| Teencode / viết tắt | 20/120 | 16.7% | 94 | 1 | 0 |
| Văn nói kiểu chat | 20/120 | 16.7% | 120 | 1 | 0 |

![Biểu đồ](robustness.png)

## Cách đọc
- Câu gốc là nguyên bản bộ khó đã đóng băng, không phải bản đối chứng đổi YYYYQn. Cùng một lỗi đọc kỳ có thể xuất hiện ở nhiều kiểu nhiễu.
- Tất cả 120 câu đều được đo cho mỗi kiểu, kể cả khi phép biến đổi không thay đổi chữ. Cột số câu thay đổi giúp nhận biết điều này.
- Có thể tăng hoặc giảm điểm do cách biến đổi kích hoạt các nhánh parser khác nhau; không ép tỷ lệ giảm đều.
- Bộ mới gồm 60 supported, 36 frontier và 24 abstention; summary.json có tỷ lệ từng nhóm cho từng kiểu.
- Các câu trong một họ có tương quan. Không diễn giải như 840 câu độc lập hoặc độ chính xác Gemini.
- Kiểm tra tự động giữ nguyên số, dấu so sánh, ký hiệu 3 ký tự; chưa có người độc lập duyệt toàn bộ biến thể để xác nhận nghĩa.
- Bộ cũ 99–100% được giữ lại; bộ mới dùng câu hỏi và scorer chặt hơn nên không coi chênh lệch là tác động riêng của nhiễu.

Thời gian đo và ghi CSV: 144.3 giây (chưa tính vẽ biểu đồ).
