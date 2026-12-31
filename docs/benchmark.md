# Benchmark NLP

Bộ hiện hành so sánh bộ luật với Gemini `llm_full` trên **120 mục** (90 cơ bản, 30 tổ hợp), mỗi mục có bảy cách diễn đạt. Mỗi phương pháp có **840 đầu vào**, dùng chung snapshot, đáp án và cách chấm.

Đây là bộ **phát triển/hiệu chỉnh** từ các câu đã biết. Bảy biến thể của một mục có tương quan, nên kết quả không phải phép đo held-out độc lập hoặc điểm hội thoại nhiều lượt trên web.

## Kết quả đã lưu

| Kiểu | Bộ luật | Gemini |
| --- | ---: | ---: |
| Câu gốc | 97/120 — 80,8% | 115/120 — 95,8% |
| Không dấu | 97/120 — 80,8% | 116/120 — 96,7% |
| Viết thường | 96/120 — 80,0% | 112/120 — 93,3% |
| Gõ sai chính tả | 97/120 — 80,8% | 114/120 — 95,0% |
| Thêm từ đệm | 97/120 — 80,8% | 114/120 — 95,0% |
| Teencode/viết tắt | 96/120 — 80,0% | 116/120 — 96,7% |
| Văn nói kiểu chat | 95/120 — 79,2% | 106/120 — 88,3% |
| **Tổng** | **675/840 — 80,4%** | **793/840 — 94,4%** |

- [Kết quả bộ luật](../reports/benchmark/RESULTS.md).
- [So sánh và biểu đồ](../reports/benchmark/gemini_llm_full/RESULTS.md).
- `reports/benchmark/gemini_llm_full/checkpoint.jsonl`: dự đoán từng lượt.
- `completion_audit.json`: kiểm tra đủ 840 dự đoán; `run_manifest.json`: model và checksum đầu vào.

Cả bảy kiểu Gemini lấy từ checkpoint hoàn tất. Các tỷ lệ tổng hợp cũ trong `external_results.json` chỉ được giữ làm thông tin nguồn, không thay thế các dự đoán đã đủ.

## Dữ liệu và cách chấm

`evaluation/questions/benchmark/` lưu câu hỏi, gold, biến thể, ví dụ và manifest. Nhóm cơ bản gồm 60 mục test cùng 30 mục dev của bộ khuôn mẫu; nhóm tổ hợp lấy ba mục theo ID của mỗi họ supported. Kỳ `YYYYQn` được chuẩn hóa thành `quý n/YYYY`, giữ nguyên đáp án.

Một lượt đúng phải khớp hành động; với `execute`, còn phải khớp tập dòng, khóa, thứ tự khi cần và các cột chỉ tiêu theo `answer_spec`. Mã chạy được nhưng trả sai chỉ tiêu hoặc phạm vi vẫn bị tính sai. Gemini `llm_full` sinh mã từ schema, từ điển và ví dụ; đây là phương pháp thí nghiệm, khác chế độ `gemini` gọi API cho mọi lượt trên web.

## Chạy và xuất lại

```powershell
python scripts/evaluate_benchmark.py --robustness
python scripts/plot_benchmark_comparison.py
python scripts/export_benchmark_comparison.py
```

Lệnh đầu đánh giá bộ luật. Hai lệnh sau chỉ đọc kết quả lưu, không gọi Gemini. Để đo Gemini trong một lần chạy mới:

```powershell
python scripts/evaluate_gemini.py --robustness --allow-network --run-id new_run
```

`--data-root` chọn thư mục snapshot; `--env-root` chọn thư mục chứa `.env`. Runner lưu checkpoint sau mỗi câu; lỗi API/quota giữ tiến độ và dừng. Chỉ tiếp tục cùng run-id khi hợp đồng code/model/dữ liệu còn khớp; nếu đổi code suy luận, tạo run-id mới. `--cache-only` không gọi HTTP; `--max-items N` giới hạn số lượt mới.

Cache trong `data/llm_cache/benchmark/` được Git bỏ qua. Token được ghi nhận có thể bao gồm phản hồi phát lại, không đồng nghĩa số token tính phí. Script `migrate_gemini_checkpoint.py` được giữ để truy xuất lần đổi tên metadata trước đây, không dùng ghép các lần chạy khác hợp đồng.

<a id="archived-benchmarks"></a>

## Bộ thử nghiệm bổ sung

Các bộ nguồn được giữ để tái lập, không cộng điểm của chúng vào benchmark hiện hành:

| Bộ | Thiết kế và vai trò |
| --- | --- |
| `nlp_bench_v2` | 180 câu khuôn mẫu, chia examples/dev/test theo họ câu; là nguồn cho nhóm cơ bản |
| `nlp_stress_v1–v3` | Câu viết tay dùng phân tích lỗi và kiểm tra trước/sau khi sửa parser |
| `nlp_hard_v1` | 120 câu: 60 supported, 36 frontier, 24 abstention; nguồn cho nhóm tổ hợp và kết quả bổ sung trên web |
| `nlp_balanced_v1` | Bộ hiệu chỉnh cũ, đã ngừng dùng; chỉ giữ đầu vào phục vụ truy xuất lịch sử |

Với bộ khó, supported là phép tính trong phạm vi hiện có; frontier cần mở rộng hoặc kết hợp thao tác; abstention kiểm tra yêu cầu làm rõ/thiếu dữ liệu. Bộ chấm kiểm tra khóa và các cột được hỏi với dung sai rtol=1e-4, atol=1e-6. Các câu này không được thêm vào few-shot pool.

```powershell
python scripts/evaluate_hard_benchmark.py
python scripts/evaluate_hard_benchmark.py --period-diagnostic
```

Mặc định chỉ đo luật, không mạng. Biến thể `--period-diagnostic` là đối chứng hậu kiểm định dạng kỳ, không phải tập độc lập mới. Xem [kết quả bộ khó](../reports/benchmarks/nlp_hard_v1/RESULTS.md) và [độ bền](../reports/benchmarks/nlp_hard_v1/robustness/RESULTS.md).
