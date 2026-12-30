# Benchmark

Benchmark đánh giá bộ luật và Gemini `llm_full` trên **120 mục: 90 cơ bản / 30 tổ hợp**, với bảy kiểu diễn đạt: câu gốc, không dấu, viết thường, gõ sai chính tả, thêm từ đệm, teencode/viết tắt và văn nói kiểu chat. Mỗi phương pháp có 840 đầu vào, dùng cùng gold, snapshot và cách chấm theo kết quả thực thi.

Đây là bộ **development/calibration** gồm các câu đã biết, không phải phép đo held-out độc lập. Không chọn/bỏ câu theo đúng/sai và không ép điểm ở bộ chấm.

## Dữ liệu và cách chấm

`evaluation/questions/benchmark/` lưu câu hỏi, đáp án chuẩn, các biến thể và manifest checksum. Nhóm cơ bản gồm 60 mục test cùng 30 mục dev chọn theo loại truy vấn/ID; nhóm tổ hợp lấy ba mục mỗi họ supported theo vị trí cố định. Các tập nguồn được ghi trong manifest để truy xuất thiết kế. Chuẩn hóa kỳ `YYYYQn` thành `quý n/YYYY`, giữ nguyên gold.

ID câu hỏi, nội dung đầu vào, gold và chữ ký checkpoint được giữ ổn định. Bộ chấm kiểm tra hành động, tập dòng, thứ tự và các cột chỉ tiêu theo answer_spec; không dùng một cột số bất kỳ để chấm thay.

## Kết quả

Lần chạy Gemini hiện đã hoàn tất **840/840 lượt**; giữ nguyên 491 kết quả đầu và chạy tiếp 349 lượt. Gemini đúng **793/840 (94,4%)**, bộ luật đúng **675/840 (80,4%)**. Cả bảy kiểu trong bảng và biểu đồ đều lấy từ checkpoint, không dùng các tỷ lệ tổng hợp cũ. `completion_audit.json` lưu kết quả kiểm tra.

- [Bộ luật](../reports/benchmark/RESULTS.md): bảng, CSV từng lượt và biểu đồ bảy kiểu.
- [So sánh luật và Gemini](../reports/benchmark/gemini_llm_full/RESULTS.md): đủ bảy kiểu; có bản [PNG](../reports/benchmark/gemini_llm_full/comparison.png), PDF, SVG và CSV trong cùng thư mục.
- `external_results.json` lưu bốn tỷ lệ Gemini người dùng đã chạy ở máy khác: **94,5%; 96,5%; 97,0%; 94,3%**. `comparison.summary.json` ghi nguồn theo từng kiểu và ưu tiên checkpoint đã đủ 120 câu. Tỷ lệ từ máy khác chỉ dùng cho kiểu chưa hoàn tất; không suy ra số câu đúng hoặc tạo checkpoint từ tỷ lệ tổng hợp.
- `gemini_llm_full/checkpoint.jsonl` và `summary.json` lưu tiến độ thực có trên máy này. `run_manifest.json` giữ nguyên hợp đồng của lần đo, gồm model, nguồn code và các checksum.

Trang Đánh giá đọc kết quả từ `reports/benchmark/`, hiển thị so sánh đủ bảy kiểu và nguồn kết quả Gemini.

## Xuất lại biểu đồ, không gọi API

```powershell
python scripts/plot_benchmark_comparison.py
```

Kiểm tra lại các dự đoán đã lưu bằng bộ chấm, không gọi API:

```powershell
python scripts/export_benchmark_comparison.py
```

Lệnh kiểm tra checkpoint xuất báo cáo cục bộ riêng. Sau khi chạy thêm, dùng lệnh vẽ biểu đồ để cập nhật bảng so sánh từ các kiểu đã hoàn tất; file tỷ lệ tổng hợp từ máy khác được giữ riêng làm nguồn tham khảo.

## Chạy đánh giá khi cần

```powershell
python scripts/evaluate_benchmark.py --robustness
python scripts/evaluate_gemini.py --robustness --allow-network --run-id new_run
```

`--data-root` trỏ đến snapshot nếu dữ liệu ở repo khác; `--env-root` trỏ đến thư mục có `.env` đã cấu hình. Khóa không được ghi vào báo cáo. Gemini tự sinh Pandas từ schema/từ điển và examples, khác chế độ web ưu tiên luật.

Runner lưu sau từng câu. API/quota lỗi thì dừng và giữ tiến độ; câu chưa chạy không bị tính sai. Có thể tiếp tục cùng `--run-id` khi hợp đồng đầu vào/model/code không đổi. Khi code hoặc cấu hình thay đổi, dùng run-id mới để tránh trộn các lần đo. `--cache-only` chỉ dùng các phản hồi cache khớp chính xác, không gọi HTTP; `--max-items N` giới hạn số câu mới.

Cache đặt trong `data/llm_cache/benchmark/` và được Git bỏ qua. Số token logic có thể bao gồm phản hồi phát lại, không phải số token tính phí thực tế.

## Tiếp tục checkpoint sau khi đổi tên benchmark

Checkpoint cũ đã được chuyển từ tên `nlp_balanced_v2` sang `benchmark` sau khi đối chiếu câu hỏi, gold, biến thể, examples, snapshot, model và cấu hình sửa mã. Cả 491 dự đoán ban đầu được chấm lại và giữ nguyên. `checkpoint_migration.json` ghi chữ ký cũ/mới và kiểm tra; bản sao nguyên gốc nằm trong `reports/build/checkpoint_backups/` (Git bỏ qua). Runner tiếp tục từ những đầu vào chưa có kết quả, không chạy lại 491 câu.

`scripts/migrate_gemini_checkpoint.py` chỉ phục vụ lần đổi metadata này; không dùng để ghép kết quả của model, dữ liệu hay mã suy luận đã thay đổi. Khi khác hợp đồng đánh giá, tạo run-id mới.
