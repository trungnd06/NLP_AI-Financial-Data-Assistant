# Kết quả benchmark khó nlp_hard_v1

Bộ câu hỏi được đóng băng trước khi chạy; không sửa parser hoặc lọc câu theo kết quả.
Đây là bộ thử thách tự biên soạn, chưa được người gán nhãn độc lập duyệt; không đại diện thống kê cho mọi người dùng.
Điểm thấp ở nhóm mở rộng là khoảng trống tính năng, không tự động là lỗi trong phạm vi đã cam kết.

| Phương pháp | Test cũ | Đã hỗ trợ (60) | Mở rộng (36) | Hỏi lại/thiếu dữ liệu (24) | Toàn bộ (120) |
|---|---:|---:|---:|---:|---:|
| rule_based | 100.0% | 11.7% | 5.6% | 50.0% | 17.5% |

## Đối chứng định dạng kỳ (hậu kiểm, không phải held-out mới)

Sau khi quan sát lỗi parser đọc `2024Q1` thành năm 1, đổi toàn bộ kỳ dạng YYYYQn sang `quý n/YYYY` cho TẤT CẢ câu, giữ nguyên gold; không chọn riêng câu sai. Không sửa bộ câu hỏi gốc hoặc parser.

| Phương pháp | Nguyên bản | Đổi định dạng kỳ | Đã hỗ trợ | Mở rộng | Hỏi lại/thiếu dữ liệu |
|---|---:|---:|---:|---:|---:|
| rule_based | 17.5% | 25.8% | 25.0% | 0.0% | 66.7% |

Điểm nguyên bản bị chi phối bởi một lỗi định dạng kỳ dùng lặp lại; không diễn giải 120 câu như 120 quan sát độc lập. Hai điều kiện chấm cùng scorer.

Không gộp điểm test cũ và bộ khó thành một tỷ lệ chung. Test cũ dùng scorer gốc; bộ khó yêu cầu đúng tên cột số liệu, đủ hàng, khóa duy nhất và thứ tự xếp hạng.
Các phương pháp không có trong bảng CHƯA được đo; không suy diễn điểm luật thành điểm Gemini/hybrid.

## Chi tiết theo họ câu

| Họ câu | Nhóm | rule_based |
|---|---|---:|
| ambiguous_metric | abstention | 2/6 |
| ambiguous_period | abstention | 1/6 |
| annual_multi_trend | supported | 4/6 |
| cross_period_filter | frontier | 0/6 |
| filtered_industry_total | frontier | 0/6 |
| filtered_rank | supported | 0/6 |
| growth_ranking | frontier | 0/6 |
| inclusive_unit | supported | 0/6 |
| industry_statistic | supported | 0/6 |
| metric_comparison | supported | 0/6 |
| multi_metric | supported | 1/6 |
| negated_union | supported | 0/6 |
| nested_logic | supported | 0/6 |
| period_delta | frontier | 0/6 |
| previous_quarter | supported | 2/6 |
| streak_exclusion | supported | 0/6 |
| ttm_sum | frontier | 2/6 |
| unavailable_metric | abstention | 3/6 |
| unknown_entity | abstention | 6/6 |
| weighted_margin | frontier | 0/6 |

Sai từng câu và mã dự đoán nằm trong CSV đi kèm. SHA-256 câu hỏi: `1cac17d64c12478c56195ebbf737babf7d5c1dc5af729ec3f01e35afff76945f`.
