# Hội thoại và ngữ cảnh kết quả

Web mặc định dùng `nlp.default_method: gemini`: mỗi câu hỏi hợp lệ gọi Gemini trực tiếp, kể cả chào hỏi, kiến thức thông thường và yêu cầu làm rõ. Cần `GEMINI_API_KEY` hoặc `GEMINI_API_KEYS`; chế độ này bỏ qua cache phản hồi. Những phương pháp benchmark khác giữ cách xử lý riêng.

## Hỏi nối tiếp

Ví dụ:

1. `Doanh thu HPG năm 2024`.
2. `Còn lợi nhuận?` — giữ doanh nghiệp và kỳ, đổi chỉ tiêu.
3. `So với năm trước tăng bao nhiêu?` — dùng chỉ tiêu và kỳ đang xem.
4. `So sánh thêm HSG` — so sánh hai doanh nghiệp ở kỳ chính.

Bộ phân giải nhận diện thông tin mới và phần cần kế thừa. Gemini nhận câu hỏi gốc, câu đã bổ sung và lịch sử rút gọn. Frame từ câu trả lời thành công được giữ cho lượt sau; giao diện hiển thị **Đã hiểu theo hội thoại** để kiểm tra.

Câu hỏi đầy đủ được xử lý độc lập. Tham chiếu `nó` sau khi so sánh nhiều doanh nghiệp phải được hỏi lại; `nó` được phân biệt với chỉ tiêu `nợ` trước khi bỏ dấu. `Quý trước` có xử lý chuyển quý 1 về quý 4 năm trước. Mốc `mới nhất` lấy từ kỳ thực tế của kết quả.

## Hỏi trên bảng vừa trả về

```text
Top 5 doanh nghiệp doanh thu cao nhất năm 2024
Trong số đó, công ty nào có lợi nhuận âm?
So sánh CFO của những công ty trên
```

`Trong số đó`, `những công ty trên`, `các doanh nghiệp đó` dùng các mã thực sự có trong bảng gần nhất. Có thể chọn theo vị trí: `công ty thứ hai`, `hai doanh nghiệp cuối cùng`. Thứ tự tham chiếu là **Thứ tự DN** do máy chủ trả về, kể cả khi người dùng sắp xếp lại bảng trên giao diện.

Phạm vi nhóm chỉ giữ danh sách mã, không giữ ngầm top-k, bộ lọc hoặc ngành của truy vấn tạo nhóm. Ví dụ hỏi CFO 2023 sau top doanh thu 2024 sẽ tra đúng các mã đã chọn ở năm 2023. Mã nêu thêm phải thuộc nhóm; muốn mở rộng nhóm, hỏi một câu độc lập.

Hệ thống giữ tối đa 100 mã cùng thứ tự kết quả, không giữ toàn bộ DataFrame. Bảng rỗng, quá nhiều mã hoặc câu tham chiếu chưa rõ sẽ được hỏi lại. Chào hỏi/giải thích chỉ số giữ nhóm gần nhất; câu hỏi độc lập tạo bảng mới sẽ thay nhóm. Một số thao tác tổng hợp cả nhóm hoặc chọn kỳ lịch sử cho điểm rủi ro chưa được hỗ trợ.

## API và vòng đời phiên

- `POST /api/ask`: gửi `question`, tùy chọn `method` và `conversation_id`. Lượt đầu bỏ ID để tạo phiên.
- Phản hồi `conversation` chứa `id`, `turn`, `used_context`, `inherited`, `resolved_question`, `reset`, `cleared`.
- `DELETE /api/conversations/{conversation_id}`: xóa phiên, trả 204.
- Mỗi tab giữ ID riêng trong bộ nhớ JavaScript; tải lại trang hoặc nhấn **Hội thoại mới** bắt đầu phiên khác.

Cấu hình mặc định: tối đa 128 phiên, TTL 1.800 giây. Phiên đang xử lý không bị đẩy khỏi bộ nhớ; hết chỗ khi mọi phiên đều bận trả 429. Bộ nhớ thuộc một tiến trình Uvicorn, mất khi restart/deploy; chưa đồng bộ nhiều thiết bị.

Lịch sử gửi Gemini tối đa 3 cặp hỏi–đáp, 1.000 ký tự mỗi tin. Câu truy vấn đã bổ sung dài quá 2.000 ký tự được yêu cầu rút gọn. Không lưu mã LLM hay câu giải thích làm lệnh cho lượt sau.

## Nguồn trả lời

- Câu hỏi số liệu đã được parser hiểu dùng truy vấn hiện có trên snapshot.
- Câu ngoài khả năng parser có thể dùng mã Gemini sinh; mã phải qua AST và sandbox, tối đa `nlp.max_repairs` lần sửa.
- Câu kiến thức/trò chuyện do Gemini trả lời, không được gắn nguồn BCTC như một số liệu đã tra cứu.
- Không có công cụ tìm web hay nguồn giá trực tiếp. API lỗi được báo rõ, không tự đổi thành câu trả lời từ luật.

Thay đổi hội thoại không cần tải thêm dữ liệu hay train mô hình. Các ví dụ và unit test này không thay thế benchmark độc lập về hội thoại nhiều lượt.

## Module và kiểm tra

`nlp/conversation.py` phân giải câu hỏi; `nlp/result_context.py` quản lý phạm vi bảng; `assistant/conversation.py` quản lý phiên và khóa; `app/server.py` kết nối API. Notebook 12 và 13 minh họa hai loại ngữ cảnh.

```powershell
python -m pytest tests/nlp/test_conversation.py tests/nlp/test_result_context.py -q
node tests/app/test_conversation_ui.cjs
python scripts/check_notebooks.py 12 13
```
