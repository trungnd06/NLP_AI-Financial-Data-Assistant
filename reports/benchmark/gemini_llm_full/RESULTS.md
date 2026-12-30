# Benchmark — so sánh bộ luật và Gemini

Toàn bộ bảy kiểu lấy từ checkpoint đã hoàn tất và có dự đoán từng câu. Không gọi API hoặc chạy lại benchmark khi xuất biểu đồ.

| Kiểu | Bộ luật | Gemini · llm_full | Nguồn Gemini |
|---|---:|---:|---|
| Câu gốc | 80,8% (97/120) | 95,8% | Checkpoint trong repo |
| Không dấu | 80,8% (97/120) | 96,7% | Checkpoint trong repo |
| Viết thường | 80,0% (96/120) | 93,3% | Checkpoint trong repo |
| Gõ sai chính tả | 80,8% (97/120) | 95,0% | Checkpoint trong repo |
| Thêm từ đệm | 80,8% (97/120) | 95,0% | Checkpoint trong repo |
| Teencode / viết tắt | 80,0% (96/120) | 96,7% | Checkpoint trong repo |
| Văn nói kiểu chat | 79,2% (95/120) | 88,3% | Checkpoint trong repo |

![So sánh đủ 7 kiểu](comparison.png)

Ưu tiên kết quả checkpoint đủ 120 câu mỗi kiểu. Tỷ lệ tổng hợp từ máy khác chỉ dùng khi kiểu đó chưa chạy đủ; không quy đổi thành số câu đúng hoặc tạo checkpoint.

Bộ hiệu chỉnh/phát triển đã biết, không phải tập kiểm thử độc lập. Gemini llm_full tự sinh mã, khác chế độ web ưu tiên luật.

Tái tạo biểu đồ hoàn toàn offline: `python scripts/plot_benchmark_comparison.py`.
