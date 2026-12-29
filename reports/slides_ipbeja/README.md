# Slide báo cáo theo template IPBeja

Bộ mới nằm riêng tại `reports/slides_ipbeja/`, không ghi đè bộ cũ trong `reports/slides/`.

- `slide.pdf`: bản PDF trình chiếu hiện dùng, **20 trang**; các trang 9–11 và 18 đã cập nhật theo benchmark; trang 20 có nút mở demo và phần website với URL, nút mở web, mã QR.
- `benchmark_validation.json`: checksum, trang đã thay và kiểm tra 15 trang còn lại không đổi hình ảnh so với bản gốc.
- `main.tex`: nguồn Beamer thay thế, đã đồng bộ số liệu benchmark; chưa biên dịch XeLaTeX lại trên máy này.
- Nguồn Beamer dùng XeLaTeX, tỉ lệ 16:9; bố cục và thứ tự trang khác bản PDF màu xanh hiện dùng.
- `metadata.tex`: sửa tên và lớp/giảng viên tại đây; ngày đã được ẩn. Tên được cung cấp: Trần Hồng Việt.
- `slides/01_overview.tex`: bài toán, kiến trúc, dữ liệu, pipeline.
- `slides/02_nlp.tex`: QueryFrame, sinh mã, sandbox, hội thoại và kết quả benchmark đủ bảy kiểu.
- `slides/03_risk.tex`: nhãn khởi phát suy giảm, 6 tín hiệu, emerging patterns, kết quả v3 và lý do thiết kế lại từ v2.
- `slides/04_product.tex`: web, kiểm chứng, triển khai, giới hạn và kết luận.
- `main.bib`: thông tin đầy đủ của ba tài liệu phương pháp để tra cứu; bản slide dùng tên ngắn và link ở trang cuối.
- `resources/`: ảnh web US và biểu đồ từ số liệu thật của repo.
- `fonts/`: TeX Gyre Pagella cùng thông tin giấy phép để tái lập font.
- `speaker_notes.md`: lời dẫn từng slide, demo 2–3 phút, chia phần và câu hỏi thường gặp.
- `evidence.md`: nguồn số liệu, phiên bản và phạm vi kiểm tra.
- `cap_nhat_v3.md`: danh sách chữ/số cần đổi trên `slides (1).pdf` (bản xuất từ HTML, không có nguồn trong repo) để khớp v3.

Số liệu cảnh báo trong bộ LaTeX, `resources/risk_results.pdf`, `web_overview.png`, `web_risk.png` và `speaker_notes.md` đã theo `risk_519_v3` (16/12/2026). Bản PDF màu xanh chỉ được thay các trang benchmark nêu trên; phần cảnh báo của PDF đầu vào được giữ nguyên. Nguồn LaTeX cảnh báo dùng risk_519_v3 và cần biên dịch trên Overleaf nếu chọn bản Beamer.

## Mở trên Overleaf

1. Upload ZIP `ai_financial_assistant_overleaf.zip` ở cùng thư mục dưới dạng **New Project → Upload Project**.
2. Chọn **Main document: main.tex**, **Compiler: XeLaTeX**.
3. Recompile; không cần Biber vì tài liệu tham khảo được viết trực tiếp, ngắn gọn kèm link.
4. Sửa `metadata.tex`; thay phần tác giả để mọi thành viên có tên đúng, không suy từ tài khoản GitHub.

ZIP chỉ chứa nguồn cần thiết và tài nguyên slide; không chứa `.env`, API key, dữ liệu thô, mô hình hay file thực thi công cụ.

## Biên dịch ở máy có TeX

Mở terminal trong thư mục này:

```powershell
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
```

Nếu có latexmk: `latexmk -xelatex main.tex`.

## Những điều chỉnh từ template được gửi

Giữ Rochester, outer theme infolines, bảng màu `estigred`/`ipbgreen`/`ipbbrown`, footline số trang, cấu trúc `slides/<topic>.tex`, font Pagella. Theo yêu cầu chỉnh sửa, bỏ các dòng nguồn nhỏ dưới từng trang, ẩn ngày bìa và gom tài liệu tham khảo ngắn kèm link vào trang cuối. Chuyển ngôn ngữ sang tiếng Việt, đổi tỉ lệ 16:9. Font sans của Beamer cũng được đặt Pagella để font có tác dụng lên nội dung slide. Logo IPBeja không được cung cấp và dự án không có liên kết IPBeja; dùng biểu tượng biểu đồ TikZ của dự án, không tự gắn tên trường của template lên bài báo cáo.

Thông tin giảng viên/lớp và các thành viên khác chưa được xác nhận nên không bịa vào slide. Tối đa 20 slide là yêu cầu của `de_bai.md`, kể cả tài liệu tham khảo; không dùng overlay để sinh thêm trang.

## Lưu ý trước khi thuyết trình

Mở web trước để kiểm tra server. Dữ liệu đóng băng đến 2025Q4; cảnh báo 2026Q1 là kết quả suy luận của snapshot, không phải dự báo quý kế tiếp so với ngày trình bày. Các số liệu thực nghiệm là kết quả đã lưu, không được tính lại bằng cách gọi Gemini trong quá trình làm slide. Xem `speaker_notes.md` để trình bày đúng giới hạn và kết quả âm.

## Cập nhật benchmark trong PDF hiện dùng

`python scripts/update_benchmark_slides.py` đọc kết quả từ `reports/benchmark/`, thay các trang 9–11 và 18, thêm demo và website ở trang 20, giữ nguyên 15 trang còn lại. Bản gốc được lưu trong `reports/build/slides_update/source_original.pdf`. Lệnh dùng các thư viện trong extra `report`, không gọi API.

Nguồn số liệu: `reports/benchmark/summary.json` và `gemini_llm_full/comparison.summary.json`. Bốn tỷ lệ Gemini từ máy khác giữ nguyên 94,5%; 96,5%; 97,0%; 94,3%; nguồn chi tiết nằm trong speaker_notes.md và evidence.md.

Demo của nhóm: [Google Drive](https://drive.google.com/drive/folders/1TdxeB6PnHxbPp41MiHFdtqfELxsBniI2?usp=sharing), chỉ có nút mở video. Website: [ai-financial-assistant-us.onrender.com](https://ai-financial-assistant-us.onrender.com/), có URL hiển thị, nút mở và mã QR trên slide cuối. QR chỉ trỏ đến website.
