# Hội thoại có ngữ cảnh

Trợ lý kết hợp Gemini với QueryFrame đã được xác nhận trong từng phiên để hiểu câu hỏi nối tiếp.
Chế độ web mặc định gọi Gemini ở mọi lượt; các phương pháp benchmark cũ vẫn giữ cách xử lý đã đo.
Ví dụ: `Doanh thu HPG năm 2024` → `Còn lợi nhuận?` → `So với năm trước tăng bao nhiêu?` → `So sánh thêm HSG`.
Luồng này dùng lại dữ liệu hiện có, không cần train hoặc tải thêm dữ liệu.

## Cách hoạt động

1. Trình duyệt gửi câu hỏi và ID phiên do server cấp ở lượt trước.
2. Bộ phân giải nhận diện thông tin mới và phần cần kế thừa: mã/ngành, chỉ tiêu, kỳ, phép so sánh, điều kiện, mã loại trừ.
3. Gemini nhận câu hỏi gốc, câu viết lại và lịch sử rút gọn. Câu truy vấn số liệu dùng parser/code generator và sandbox; câu kiến thức/trò chuyện nhận câu trả lời văn bản.
4. Câu trả lời hiển thị **Đã hiểu theo hội thoại** để người dùng kiểm tra cách kế thừa.
5. Một frame hợp lệ từ câu trả lời thành công được giữ lại cho lượt sau. Không lấy mã LLM hoặc câu trả lời tự do làm lệnh.

Các câu hỏi mới đã đầy đủ thông tin được xử lý độc lập. Câu chưa rõ như `nó` sau khi so sánh hai công ty sẽ được hỏi lại.
`nó` được phân biệt với chỉ tiêu `nợ` trước bước bỏ dấu.
`quý trước` tính từ kỳ đang xem, có chuyển quý 1 sang quý 4 năm trước. Với `mới nhất`, mốc lấy từ kỳ thực tế trong kết quả.
Khi so sánh thêm công ty sau câu hỏi tăng trưởng, hệ thống so sánh các công ty ở kỳ chính, không giữ ngầm cả hai kỳ.

## Cách dùng trên web

Thử lần lượt các câu trong ví dụ trên. Nhấn **Hội thoại mới** để xóa ngữ cảnh và bắt đầu lại.
Các cách nói `hội thoại mới`, `bắt đầu lại`, `chủ đề mới: ROE FPT năm 2023` cũng được hỗ trợ.
Ở chế độ mặc định `gemini`, chào hỏi/cảm ơn cũng gửi đến Gemini và giữ ngữ cảnh tài chính. Các phương pháp benchmark cũ vẫn giữ cách xử lý trước đây.

Mỗi tab có ID riêng trong bộ nhớ JavaScript; tải lại trang bắt đầu hội thoại mới.
Phiên server hết hạn sau 30 phút không hoạt động, hoặc khi Render ngủ/restart/deploy. Nếu ID cũ mất, app thông báo bắt đầu phiên mới và yêu cầu nêu lại thông tin khi cần.
Không có lịch sử bền vững hoặc đồng bộ giữa nhiều thiết bị ở phiên bản này.

## Module và notebook

| File | Vai trò |
| --- | --- |
| `src/financial_assistant/nlp/conversation.py` | Nhận diện câu nối tiếp, bổ sung ngữ cảnh, hỏi lại khi mơ hồ |
| `src/financial_assistant/assistant/conversation.py` | Quản lý phiên có TTL, giới hạn số phiên, khóa riêng để tránh đọc nhầm ngữ cảnh |
| `app/server.py` | Kết nối phiên với API hỏi đáp và API xóa phiên |
| `app/static/app.js`, `index.html` | Gửi ID phiên, hiển thị câu đã bổ sung và nút Hội thoại mới |
| `notebooks/12_conversation.ipynb` | Chạy thử từng bước, xem kết quả và kiểm tra cách ly phiên |
| `tests/nlp/test_conversation.py` | Kiểm tra ngữ nghĩa, giá trị tính toán, cách ly, TTL và API |
| `tests/app/test_conversation_ui.cjs` | Kiểm tra trình duyệt gửi ID, reset, khóa nút và escape nội dung |

## API

`POST /api/ask` nhận thêm `conversation_id` (có thể bỏ qua ở lượt đầu). Phản hồi chứa:

```json
{
  "conversation": {
    "id": "opaque-server-generated-id",
    "turn": 2,
    "used_context": true,
    "inherited": ["doanh nghiệp/ngành", "kỳ"],
    "resolved_question": "Tra cứu lợi nhuận sau thuế của HPG năm 2024",
    "reset": false,
    "cleared": false
  }
}
```

Gửi lại đúng ID đã nhận để tiếp tục. Không gửi ID nghĩa là một phiên mới.
`DELETE /api/conversations/{conversation_id}` xóa phiên; trả 204, không có JSON body.
Gọi trực tiếp `FinancialAssistant.ask()` vẫn là hỏi độc lập như trước. Dùng `ConversationalAssistant` nếu cần hội thoại trong notebook/Python.

## Giới hạn và kiểm tra

`configs/app.yaml` đặt `conversation.max_sessions: 128`, `ttl_seconds: 1800`.
Phiên đang xử lý không bị đẩy khỏi bộ nhớ; nếu mọi phiên đều bận và hết chỗ, API trả 429.
Giữ một Uvicorn worker như cấu hình Render hiện tại vì bộ nhớ phiên nằm trong tiến trình server.
Câu bổ sung dài hơn 2.000 ký tự được yêu cầu viết lại, tránh ngữ cảnh tăng không giới hạn.

Trợ lý đã hỗ trợ tham chiếu `những công ty đó`, `trong số đó` và chọn công ty theo thứ tự từ bảng gần nhất, tối đa 100 mã; xem [hỏi tiếp trên kết quả](result-context.md). Chưa nhớ một câu bất kỳ ở xa trong lịch sử.
Đổi chỉ tiêu xếp hạng trong một truy vấn có nhiều điều kiện có thể cần hỏi lại để tránh thay nhầm điều kiện.
Các số liệu benchmark và báo cáo nghiên cứu cũ không được sửa để coi đó là kết quả đánh giá hội thoại.

```powershell
python -m pytest tests/nlp/test_conversation.py -q
node tests/app/test_conversation_ui.cjs
python scripts/check_notebooks.py 12
```

## Gemini cho mọi câu hỏi trên web

`configs/app.yaml` đặt `nlp.default_method: gemini`. Mỗi câu hỏi hợp lệ gửi qua `/api/ask`
ở chế độ này đều gọi Gemini trực tiếp, kể cả chào hỏi, câu hỏi ngoài tài chính, yêu cầu xóa ngữ cảnh
và câu hỏi cần làm rõ. Web chỉ hiển thị chế độ Gemini khi cấu hình này được chọn.
Các phương pháp `rule_based`, `llm_schema`, `llm_dict`, `llm_full`, `hybrid` vẫn phục vụ notebook/benchmark;
kết quả đánh giá cũ không phải độ chính xác đã đo của chế độ mới.

- Trò chuyện/kiến thức: Gemini tạo câu trả lời; không thực thi mã kèm câu giải thích.
- Truy vấn tài chính đã được parser hiểu rõ: Gemini vẫn nhận câu hỏi; bộ truy vấn hiện có tính số liệu
  và lấy điểm rủi ro đã lưu. Giao diện phân biệt nguồn trả lời và việc đã gọi Gemini.
- Truy vấn tài chính ngoài khả năng parser: mã Gemini phải qua bộ kiểm tra AST và sandbox hiện có;
  tối đa số lần sửa lỗi trong `nlp.max_repairs`.
- Tham chiếu bảng không xác định vẫn phải hỏi lại, không tự mở rộng sang toàn thị trường.
- Giữ tối đa 3 cặp hỏi–đáp, mỗi tin tối đa 1.000 ký tự (6.000 ký tự/phiên), tách biệt giữa các phiên.
  Đây là lịch sử rút gọn; hội thoại dài có thể cần nhắc lại thông tin cũ.
- Không có công cụ tìm web hoặc nguồn giá chứng khoán trực tiếp. Câu trả lời kiến thức mô hình
  không được gắn nguồn BCTC của dự án.
- Chế độ này bỏ qua cache phản hồi để mọi lượt thật sự đến API. Số lần gọi, độ trễ và mức dùng quota
  tăng so với `hybrid`; câu cần sửa mã có thể gọi nhiều lần. Không cần train hoặc thêm dữ liệu.
- Thiếu khóa hoặc API lỗi: hiển thị lỗi rõ ràng, không âm thầm thay bằng câu trả lời từ luật.

Sau khi cập nhật code: đặt `GEMINI_API_KEY` hoặc `GEMINI_API_KEYS` trong `.env` ở local,
hoặc Environment trên Render, rồi khởi động/deploy lại app. Không cần tạo release dữ liệu mới.
Kiểm tra bằng `xin chào`, `Python là gì?`, `Doanh thu HPG năm 2024`, rồi `Còn lợi nhuận?`.
