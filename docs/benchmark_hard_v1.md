# Benchmark khó `nlp_hard_v1`

Bổ sung để kiểm tra giới hạn của hệ thống ngoài benchmark khuôn mẫu. Không đặt mục tiêu một mức điểm thấp cụ thể, không sửa parser hoặc lấy các câu sai để chọn lại tập test.

## Bộ mới gồm những gì?

120 câu, 20 họ, 6 câu mỗi họ, không trùng câu nguyên văn với `nlp_bench_v2`:

| Nhóm | Số câu | Nội dung |
|---|---:|---|
| `supported` | 60 | Điều kiện AND/OR có ngoặc; phủ định; giữ dấu bằng và đổi triệu→tỷ; lọc trước xếp hạng và loại trừ; truy vấn nhiều chỉ tiêu; so hai chỉ tiêu; tăng trưởng quý trước; diễn biến năm; chuỗi lỗ; trung vị ngành |
| `frontier` | 36 | Xếp hạng tăng trưởng cần ghép hai năm; biên lợi nhuận có trọng số; chênh lệch tuyệt đối; tổng rolling 4 quý; điều kiện chéo quý/năm; tổng ngành sau lọc |
| `abstention` | 24 | Chưa định nghĩa chỉ tiêu đánh giá; phân vân kỳ; mã không tồn tại; chỉ tiêu ngoài snapshot |

`Supported` nghĩa là ý định/phép toán thành phần đã có, không có nghĩa mọi cách ghép hoặc cách viết đều đã được parser cam kết hiểu. `Frontier` là khoảng trống mở rộng, phải báo riêng khỏi lỗi chức năng hiện có.
Đây vẫn là câu tự biên soạn theo họ, không phải bộ hội thoại thu thập từ người dùng và chưa được người gán nhãn độc lập duyệt. Sáu câu mỗi họ có tương quan; không xem là 120 mẫu độc lập để tuyên bố độ chính xác trên toàn bộ người dùng.

## Đáp án và cách chấm

- Câu hỏi và phép tính tham chiếu được viết trong `evaluation/challenge.py`, không gọi parser/codegen sản phẩm để tạo gold.
- `challenge.jsonl`, `ground_truth.jsonl` và `manifest.json` được ghi trước lượt dự đoán đầu tiên, kèm checksum của dữ liệu quý/năm/doanh nghiệp.
- Bản đo hiện tại: 90 câu thực thi, 18 `no_data`, 12 `clarify`. Trong đó 6 câu bị thiếu dữ liệu tham chiếu (kỳ thiếu/cửa sổ thiếu/năm gốc không tính được), được đổi sang `no_data` TRƯỚC khi dự đoán; không thay theo câu trả lời mô hình. Lọc ra bảng rỗng vẫn là một đáp án hợp lệ.
- Bảng phải đủ khóa, đúng tập dòng, không trùng khóa; đủ các cột số liệu được hỏi; đúng tên cột chuẩn như `revenue`, `net_income`, `growth_pct`. Cho phép cột thừa. Xếp hạng phải đúng thứ tự, hòa theo ticker tăng dần.
- Dung sai số: rtol=1e-4, atol=1e-6; không nhận một cột số bất kỳ thay cho chỉ tiêu sai. Đây là cách chấm chặt hơn scorer cũ, nên khác biệt điểm không chỉ đến từ độ khó câu hỏi.
- Câu `clarify`/`no_data` chỉ chấm nhãn hành động; chưa đánh giá chất lượng diễn đạt lời hỏi lại. Bộ này là kiểm tra một lượt, không đo hội thoại nhiều lượt.
- Không thêm các câu này vào few-shot pool. Runner chỉ lấy ví dụ từ `nlp_bench_v2/examples.jsonl`.
- Ghi fingerprint source code và snapshot, kết quả từng câu và từng họ. Không được ghi đè bộ đã đóng băng khi câu hỏi/gold/dữ liệu khác; thay đổi phải mở phiên bản mới.

## Chạy lại

Repo có sẵn dữ liệu:

```powershell
python scripts/evaluate_hard_benchmark.py
```

Nếu dữ liệu đang ở repo cũ trên máy này (đọc trực tiếp, không sao chép raw):

```powershell
python scripts/evaluate_hard_benchmark.py --data-root "D:\DHCN\HK5\NLP\AI_Financial_Data_Assistant"
```

Chỉ kiểm tra/đóng băng, chưa chạy mô hình:

```powershell
python scripts/evaluate_hard_benchmark.py --freeze-only --data-root "D:\DHCN\HK5\NLP\AI_Financial_Data_Assistant"
```

Mặc định **chỉ đo `rule_based`, không dùng khóa, không mạng**. Không báo hybrid không có LLM như một kết quả AI đã đo. Nếu muốn đo Gemini thật, đặt khóa trong môi trường hoặc `.env` của repo mới và chạy rõ phương pháp (có tiêu tốn quota):

```powershell
python scripts/evaluate_hard_benchmark.py --methods llm_full hybrid gemini --allow-network --data-root "D:\DHCN\HK5\NLP\AI_Financial_Data_Assistant"
```

`gemini` là chế độ web hiện tại; `hybrid` và `llm_full` là chế độ benchmark cũ, khác nhau. Runner không đưa gold vào prompt. Lượt `gemini` không phát lại cache. API lỗi/không có khóa thì dừng và không công bố một bảng điểm hoàn thành giả. Mỗi lần chạy summary chỉ liệt kê các phương pháp của lần chạy đó, không trộn kết quả cũ khác source/snapshot. Mô hình có thể cần nhiều lượt sửa mã; kiểm tra quota trước khi chạy cả ba phương pháp.

Đọc [bảng kết quả](../reports/benchmarks/nlp_hard_v1/RESULTS.md), `summary.json` và CSV trong cùng thư mục. Bảng `Test cũ` được chạy lại trên cùng code/snapshot với scorer cũ; không ghi đè báo cáo cũ hay gộp hai tập thành một tỷ lệ mới.

## Phát hiện định dạng kỳ và đối chứng hậu kiểm

Lượt đo đầu phát hiện parser đọc `2024Q1` thành năm 1. Vì định dạng này xuất hiện nhiều trong bộ mới, nó chi phối một phần lớn điểm thấp. Không đổi câu hỏi đã đóng băng hoặc sửa parser để né kết quả.

Một phép đối chứng **hậu kiểm** đổi tất cả `YYYYQn` thành `quý n/YYYY`, giữ nguyên gold cho toàn bộ 120 câu, không chỉ đổi câu sai:

```powershell
python scripts/evaluate_hard_benchmark.py --period-diagnostic --data-root "D:\DHCN\HK5\NLP\AI_Financial_Data_Assistant"
```

Biến thể được lưu trước lượt đo đối chứng trong `period_format_diagnostic.jsonl`, có checksum riêng trong summary; CSV `_period_diagnostic.csv` ghi từng kết quả. Đây không phải 120 câu held-out mới; mục đích là tách lỗi định dạng khỏi các lỗi khác. Không lấy riêng con số thấp nhất làm kết luận về AI.

## Tích hợp và cách dùng trong báo cáo

- Notebook 04 giới thiệu bổ sung bộ khó; notebook 09 hướng dẫn xem báo cáo. Các kết quả benchmark cũ giữ nguyên.
- `/api/evaluation` trả `hard_benchmark` từ summary nhỏ được track trong `reports/benchmarks/nlp_hard_v1/`; trang Đánh giá hiển thị bảng riêng. Push code/reports rồi deploy lại là đủ, không cần tạo release dữ liệu mới cho bảng này.
- Bảng nhiễu 99–100% cũ chỉ nói về biến đổi giữ nguyên nghĩa trên bộ khuôn mẫu; không thay bằng điểm của bộ khó hoặc khẳng định nó đo hiểu ngôn ngữ đời thường nói chung.
- Chưa đo Gemini/hybrid thì ghi rõ chưa đo, không dùng điểm luật thay thế. Sau khi dùng bộ này để sửa hệ thống, nó trở thành regression/development set; cần bộ mới do người khác viết để có đánh giá độc lập tiếp theo.


## Chạy lại biểu đồ 7 kiểu tiếng Việt trên bộ khó

```powershell
python -m pip install -e ".[report]"
python scripts/run_hard_robustness.py --data-root "D:\DHCN\HK5\NLP\AI_Financial_Data_Assistant"
```

Bảy điều kiện giống biểu đồ trình bày: câu gốc, không dấu, viết thường, một lỗi gõ,
thêm từ đệm, teencode/viết tắt, văn nói kiểu chat (`chat_style`, không cộng thêm lỗi gõ).
**120 câu mỗi kiểu, tổng 840 lượt**, chỉ dùng `rule_based`, không nạp API key, không gọi Gemini.

Các biến thể được đóng băng trong `evaluation/questions/nlp_hard_v1/robustness/` trước khi chạy;
kiểm tra tự động giữ nguyên các thành phần số/kỳ, dấu so sánh và ký hiệu 3 ký tự.
Đây là kiểm tra bề mặt, chưa phải xác nhận ngữ nghĩa đầy đủ từ người gán nhãn độc lập.
Một số phép biến đổi không thay chữ ở mọi câu; vẫn giữ mẫu số 120 và báo số câu thực sự thay đổi.
Không ép các kiểu nhiễu phải giảm điểm so với câu gốc.

Kết quả: [bảng 7 kiểu](../reports/benchmarks/nlp_hard_v1/robustness/RESULTS.md), CSV chi tiết,
`summary.json` và biểu đồ `robustness.png` / `.pdf` / `.svg` trong cùng thư mục.
Trang Đánh giá có biểu đồ bộ khó riêng, lấy summary từ repo nên không cần release dữ liệu mới.
Đây là đo trên nguyên bản có `YYYYQn`, không phải đối chứng thay định dạng kỳ.
Các tỷ lệ từng nhóm supported/frontier/abstention cũng được lưu trong summary.
