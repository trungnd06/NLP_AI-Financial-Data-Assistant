# Benchmark — bộ luật

90 mục cơ bản (60 test + 30 dev) + 30 mục tổ hợp, chọn theo họ/ID/vị trí cố định, không theo đúng/sai. Chuẩn hóa kỳ YYYYQn thành quý n/YYYY. Đây là bộ phát triển đã biết, không phải held-out độc lập.

| Biến đổi | Đúng/120 | Tỷ lệ | Nhóm cơ bản | Nhóm tổ hợp |
|---|---:|---:|---:|---:|
| Câu gốc | 97/120 | 80.8% | 98.9% | 26.7% |
| Không dấu | 97/120 | 80.8% | 98.9% | 26.7% |
| Viết thường | 96/120 | 80.0% | 97.8% | 26.7% |
| Gõ sai chính tả | 97/120 | 80.8% | 98.9% | 26.7% |
| Thêm từ đệm | 97/120 | 80.8% | 98.9% | 26.7% |
| Teencode / viết tắt | 96/120 | 80.0% | 98.9% | 23.3% |
| Văn nói kiểu chat | 95/120 | 79.2% | 97.8% | 23.3% |

![Biểu đồ](robustness.png)

Mỗi câu được chấm hành động và kết quả, giữ nguyên gold.

Thời gian chấm: 146.3 giây; chỉ dùng luật, không API.
