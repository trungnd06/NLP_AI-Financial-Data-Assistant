# Bộ hiệu chỉnh độ khó `nlp_balanced_v1`

**Ngừng sử dụng:** kết quả CSV, summary, bảng báo cáo và biểu đồ v1 đã được xóa. Bộ hiện dùng là [benchmark](benchmark.md). Tài liệu này chỉ giữ thiết kế bộ câu hỏi cũ.

Bộ này đáp ứng nhu cầu thử nghiệm một mức khó vừa hơn bộ `nlp_hard_v1`, dùng **rule_based**, không dùng Gemini. Khoảng 60% là mong muốn tham khảo khi chọn phân bố độ khó, không phải quy tắc chấm, ngưỡng lọc hoặc số liệu được chỉnh tay.

## Cách xây dựng minh bạch

- **Toàn bộ 60 mục test** của benchmark khuôn mẫu `nlp_bench_v2` làm nhóm `core`.
- **Toàn bộ 60 mục `supported`** của `nlp_hard_v1` làm nhóm `compositional`. Giữ cả câu đúng, câu sai và câu thiếu dữ liệu, không chọn từng mục dựa trên kết quả đã quan sát.
- Chuẩn hóa mọi kỳ `YYYYQn` thành `quý n/YYYY` và bỏ từ “quý” bị lặp. Không sửa parser, không thay giá trị gold, không nới cách chấm để đạt điểm mong muốn.
- Tổng **120 mục, 119 cách viết khác nhau**: có một cặp trùng sau chuẩn hóa nhưng giữ nguyên vì thiết kế gồm hai nhóm đầy đủ. Đây không phải 120 câu độc lập.
- Không đưa 36 mục mở rộng chưa hỗ trợ vào bộ này. Bộ khó cũ cùng kết quả vẫn giữ nguyên để thể hiện giới hạn chức năng.

Các câu nguồn đã từng được đánh giá và được dùng để thiết kế độ khó; **bộ này là development/calibration, không phải held-out/test độc lập**. Mô hình không tốt lên khi điểm cao hơn ở đây; chỉ phân bố câu hỏi và cách viết kỳ thay đổi. Khi trình bày, không dùng con số này để khẳng định độ chính xác trên người dùng thực tế.

## Khóa đầu vào và chấm

`evaluation/questions/nlp_balanced_v1/` chứa câu hỏi, gold, manifest nguồn và SHA-256; được lưu trước lần đo đầu. Không ghi đè nếu nguồn hay gold thay đổi. Mỗi câu truy ngược được về `source_suite` và `source_question_id`.

Chấm hành động và kết quả thực thi; giữ khóa/tập dòng/thứ tự từ answer_spec của từng câu nguồn, yêu cầu cột số liệu đã khai báo đúng tên và giá trị (rtol 1e-4, atol 1e-6), không tìm một cột số bất kỳ để chấm thay. Những câu chỉ yêu cầu tập doanh nghiệp vẫn chấm tập mã theo answer_spec gốc. So sánh công ty và bình quân ngành dùng bảng một hàng với các cột giá trị có tên, không bắt buộc ticker.

## Kết quả hiện hành

Trang Đánh giá sử dụng kết quả `benchmark`. Xem [thiết kế và lệnh chạy](benchmark.md) hoặc [bảng kết quả](../reports/benchmark/RESULTS.md).
