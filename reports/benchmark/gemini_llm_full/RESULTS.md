# Benchmark — so sánh bộ luật và Gemini

Ba nhóm đầu lấy từ kết quả Gemini đã hoàn tất trong repo; bốn nhóm cuối dùng tỷ lệ người dùng đã chạy trên máy khác. Không gọi API hoặc chạy lại benchmark khi xuất biểu đồ.

| Kiểu | Bộ luật | Gemini · llm_full | Nguồn Gemini |
|---|---:|---:|---|
| Câu gốc | 80,8% (97/120) | 95,8% | Checkpoint trong repo |
| Không dấu | 80,8% (97/120) | 96,7% | Checkpoint trong repo |
| Viết thường | 80,0% (96/120) | 93,3% | Checkpoint trong repo |
| Gõ sai chính tả | 80,8% (97/120) | 94,5% | Người dùng cung cấp từ máy khác |
| Thêm từ đệm | 80,8% (97/120) | 96,5% | Người dùng cung cấp từ máy khác |
| Teencode / viết tắt | 80,0% (96/120) | 97,0% | Người dùng cung cấp từ máy khác |
| Văn nói kiểu chat | 79,2% (95/120) | 94,3% | Người dùng cung cấp từ máy khác |

![So sánh đủ 7 kiểu](comparison.png)

Bốn tỷ lệ từ máy khác được giữ nguyên, không quy đổi thành số câu đúng hoặc tạo checkpoint giả. Checkpoint và summary tiến độ cục bộ tiếp tục mô tả đúng các lượt thực sự lưu trên máy này.

Bộ hiệu chỉnh/phát triển đã biết, không phải tập kiểm thử độc lập. Gemini llm_full tự sinh mã, khác chế độ web ưu tiên luật.

Tái tạo biểu đồ hoàn toàn offline: `python scripts/plot_benchmark_comparison.py`.
