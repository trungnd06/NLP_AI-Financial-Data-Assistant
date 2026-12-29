# Benchmark — so sánh Gemini với bộ luật

**Trạng thái: CHƯA HOÀN THÀNH — API hết quota trong ngày. Đã lưu 491/840 lượt.**

Gemini `llm_full` tự sinh mã, khác chế độ web ưu tiên luật. Cùng đầu vào, snapshot, gold và cách chấm. Bộ hiệu chỉnh đã biết, không phải held-out độc lập.

| Biến đổi | Bộ luật (đủ 120) | Gemini | Tiến độ Gemini |
|---|---:|---:|---:|
| Câu gốc | 80.8% | 95.8% | 120/120 |
| Không dấu | 80.8% | 96.7% | 120/120 |
| Viết thường | 80.0% | 93.3% | 120/120 |
| Gõ sai chính tả | 80.8% | Chưa đủ dữ liệu | 70/120 |
| Thêm từ đệm | 80.8% | Chưa đủ dữ liệu | 0/120 |
| Teencode / viết tắt | 80.0% | Chưa đủ dữ liệu | 61/120 |
| Văn nói kiểu chat | 79.2% | Chưa đủ dữ liệu | 0/120 |

Chỉ so sánh phần đã đủ 120 mục mỗi kiểu. Không coi các lượt chưa chạy là sai và không công bố điểm Gemini của toàn bộ bảy kiểu khi chưa xong.

Có 110 lượt completion dùng cache khớp chính xác. Tổng token logic input/output gồm cả phản hồi phát lại: 2490867/70703; không phải số token tính phí thực tế. Không dùng khóa mới hoặc gọi thêm API trong bước xuất báo cáo này.

Đã kiểm tra lại từng kết quả lưu: 491 lượt tái lập cùng giá trị đúng/sai từ predicted_result, không chỉ tin số trong summary.

## Tiếp tục khi quota được cấp lại

Chạy lại cùng lệnh bên dưới; checkpoint bỏ qua các lượt đã hoàn thành, không chạy lại từ đầu:

```powershell
python scripts/evaluate_gemini.py --robustness --allow-network --data-root "D:\DHCN\HK5\NLP\AI_Financial_Data_Assistant" --env-root "D:\DHCN\HK5\NLP\AI_Financial_Data_Assistant"
```

Cache-only không gọi mạng: thay `--allow-network` bằng `--cache-only`. Tất cả đầu vào chưa có phản hồi cache vẫn để pending.
