# Slide báo cáo

Bản trình chiếu mới nhất: [AI_Financial_Assistant_LaTeX_INTER_v3_benchmark_updated.pdf](AI_Financial_Assistant_LaTeX_INTER_v3_benchmark_updated.pdf), **32 trang**.

Đã cập nhật các trang PDF **14, 16, 17 và 18** theo kết quả Gemini đủ **840/840 lượt**. Bộ luật đúng **675/840 (80,4%)**; Gemini llm_full đúng **793/840 (94,4%)**. Cả bảy nhóm đều dùng dự đoán đã lưu và được chấm lại. Giữ nguyên 28 trang khác, phần cảnh báo tài chính, thành viên, giảng viên và mọi liên kết.

Bản đầu vào `AI_Financial_Assistant_LaTeX_INTER_v3_with_experiments.pdf` được giữ riêng do đang mở trong ứng dụng xem PDF. Bản sao lưu theo checksum nằm trong `reports/build/measured_benchmark_update/`.

- [Lời dẫn benchmark](benchmark_speaker_notes.md): kịch bản cho các trang PDF 14, 16, 17 và 18.
- [measured_benchmark_validation.json](measured_benchmark_validation.json): checksum, nguồn số liệu, danh sách 28 trang giữ nguyên và kết quả đối chiếu liên kết.
- [risk_history_experiment.json](risk_history_experiment.json) và [risk_history_slide_notes.md](risk_history_slide_notes.md): bằng chứng và lời dẫn cho trang đối chứng lịch sử tài chính đã có trong bản 32 trang.
- [script_slides_1_9.md](script_slides_1_9.md): lời dẫn chín trang đầu; [system_overview_for_presenter.md](system_overview_for_presenter.md): tổng quan để chuẩn bị phản biện.
- [evidence.md](evidence.md): nguồn và giới hạn diễn giải.

## Cập nhật từ kết quả đã lưu

```powershell
python scripts/update_measured_benchmark_slides.py
```

Lệnh đọc `reports/benchmark/`, xuất bản PDF cập nhật dưới tên mới và đối chiếu các trang ngoài phần benchmark. Cần extra `report` (PyMuPDF, ReportLab, Matplotlib). Không gọi API, chạy lại benchmark hoặc huấn luyện. Có thể chỉ định `--source` và `--output` cho một bản PDF 32 trang tương ứng.

Các biểu đồ theo độ phức tạp dùng đủ bảy kiểu viết. Trang họ tác vụ dùng 21 lượt mỗi họ (3 mục × 7 kiểu), tổng 210 lượt; có 4/10 họ đạt 21/21. 840 đầu vào không phải 840 câu hỏi độc lập; đây là bộ phát triển/hiệu chỉnh đã biết.

## Nguồn Beamer tham khảo

`main.tex`, `metadata.tex`, `slides/`, `fonts/`, `resources/` và `ai_financial_assistant_overleaf.zip` thuộc bộ Beamer **20 trang cũ**, có bố cục và thứ tự khác PDF mới 32 trang. Số liệu benchmark và các hình được đồng bộ để tham khảo; chưa biên dịch lại XeLaTeX trên máy này. `speaker_notes.md` có lời dẫn theo bộ cũ; dùng `benchmark_speaker_notes.md` khi trình bày bốn trang mới.

Để dùng nguồn Beamer, upload ZIP lên Overleaf, chọn `main.tex` và compiler **XeLaTeX**. Ngày đã ẩn, tài liệu tham khảo viết ngắn gọn kèm link ở trang cuối. ZIP không chứa API key, `.env`, dữ liệu thô hoặc mô hình.

Website: [ai-financial-assistant-us.onrender.com](https://ai-financial-assistant-us.onrender.com/). Demo: [Google Drive](https://drive.google.com/drive/folders/1TdxeB6PnHxbPp41MiHFdtqfELxsBniI2?usp=sharing). Liên kết và mã QR trên PDF được giữ nguyên.
