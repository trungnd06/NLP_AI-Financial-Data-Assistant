# Hiểu hệ thống để trình bày 9 trang đầu

Áp dụng cho **9 trang đầu của `AI_Financial_Assistant_LaTeX_INTER_v3.pdf`**, bản 31 trang người dùng cập nhật ngày 30/12/2026. Trang 9 PDF là **“Biểu diễn trung gian: liên kết câu hỏi với lược đồ dữ liệu”**, có số 07/25 ở chân trang.

Tài liệu này giải thích hệ thống và các điểm dễ bị hỏi. Lời nói theo từng slide nằm trong [script_slides_1_9.md](script_slides_1_9.md).

## 1. Một câu mô tả toàn bộ đồ án

**Hệ thống dùng ngôn ngữ tự nhiên để truy vấn báo cáo tài chính đã chuẩn hóa, thực thi phép tính bằng Pandas và trả kết quả kèm căn cứ; cùng dữ liệu đó còn được dùng để xây dựng cảnh báo sớm tài chính.**

Có ba phần cần phân biệt:

| Phần | Nhận gì? | Làm gì? | Trả gì? |
|---|---|---|---|
| Xử lý dữ liệu | BCTC và thông tin doanh nghiệp/ngành | Chuẩn hóa chỉ tiêu, kỳ, đơn vị; kiểm tra chất lượng; tạo bảng và đặc trưng | Dữ liệu quý/năm có phiên bản và nguồn |
| Trợ lý NLP | Câu hỏi tiếng Việt và ngữ cảnh hội thoại | Hiểu yêu cầu, liên kết lược đồ, tạo và kiểm tra truy vấn | Bảng, biểu đồ, cách hiểu, mã và nguồn |
| Cảnh báo sớm | Lịch sử tài chính và chuỗi tín hiệu | Khai phá mẫu, huấn luyện/chọn mô hình offline, lưu điểm và căn cứ | Xếp hạng cảnh báo và thông tin giải thích |

Bạn trình bày phần nền tảng dữ liệu và NLP. Chỉ cần giới thiệu nhánh cảnh báo ở mức quan hệ với hệ thống; phần phương pháp và kết quả chi tiết nằm ở các trang sau.

## 2. Hai thời điểm hoạt động của hệ thống

```mermaid
flowchart TD
    A[BCTC CafeF và phân ngành VNDirect] --> B[Chuẩn hóa, kiểm tra, lưu nguồn]
    B --> C[Bảng quý df, bảng năm dfy, đặc trưng]
    C --> D[Câu hỏi và ngữ cảnh hội thoại]
    D --> E[Hiểu yêu cầu, liên kết cột và kỳ]
    E --> F[Sinh truy vấn bằng luật hoặc Gemini]
    F --> G[Kiểm tra AST và thực thi trong sandbox]
    G --> H[Bảng, biểu đồ, cách hiểu và nguồn]
    C --> I[Chuỗi tín hiệu và khai phá mẫu offline]
    I --> J[Huấn luyện, chọn mô hình và lưu điểm cảnh báo]
    J --> K[Web tra cứu điểm và căn cứ]
```

**Khi chuẩn bị dữ liệu/thí nghiệm:** nhóm thu thập, chuẩn hóa, tính đặc trưng, khai phá mẫu và huấn luyện mô hình cảnh báo. Snapshot và artifact được lưu để sử dụng lại.

**Khi người dùng hỏi trên web:** ứng dụng nạp các bảng đã chuẩn bị, xử lý câu hỏi và chạy truy vấn. Một lượt chat không chạy lại toàn bộ notebook, thu thập nguồn hay huấn luyện mô hình cảnh báo.

Nguồn mã: `data/normalize.py`, `data/features.py`, `assistant/service.py`, `assistant/gemini.py`, `execution/runner.py` trong `src/financial_assistant/`.

## 3. Một ví dụ đi hết pipeline

Câu hỏi xuyên suốt trang 8–9 PDF:

> Top 5 doanh nghiệp có doanh thu cao nhất năm 2024.

### Bước A — Liên kết ngôn ngữ với dữ liệu

| Cụm trong câu | Hệ thống cần hiểu |
|---|---|
| “doanh thu” | Chỉ tiêu `revenue` |
| “doanh nghiệp” | Đối tượng là doanh nghiệp trong phạm vi dữ liệu |
| “năm 2024” | Dùng dữ liệu năm, lọc `year = 2024` |
| “cao nhất” | Xếp giảm dần |
| “Top 5” | Giới hạn 5 kết quả |

**Schema linking** là nối cách gọi của người dùng với cột/bảng/đối tượng trong lược đồ dữ liệu. Ví dụ `doanh thu thuần` nối với `revenue`, `lợi nhuận sau thuế` nối với `net_income`, `Hòa Phát` nối với mã `HPG`.

### Bước B — Ghi yêu cầu thành khung có cấu trúc

Các trường chính của QueryFrame có thể được minh họa như sau; đây là phần rút gọn, không phải toàn bộ JSON của API:

```json
{
  "action": "execute",
  "intent": "rank",
  "metrics": ["revenue"],
  "period": {"kind": "year", "year": 2024},
  "k": 5,
  "order": "desc"
}
```

Khung này giúp giữ riêng từng ràng buộc và hiển thị cách hiểu cho người dùng. Thiếu năm, hiểu nhầm chỉ tiêu hoặc đảo thứ tự đều có thể dẫn tới kết quả sai dù chương trình vẫn chạy được.

### Bước C — Tạo phép tính

Mã tương đương để hiểu ý tưởng:

```python
data = dfy.loc[(dfy['year'] == 2024) & dfy['revenue'].notna()]
result = data.sort_values(
    ['revenue', 'ticker'], ascending=[False, True]
).head(5)
result = result[['ticker', 'short_name', 'year', 'revenue']]
```

Đọc thành lời: **chọn bảng năm → lọc năm 2024 và dữ liệu doanh thu hiện có → sắp giảm dần → lấy 5 doanh nghiệp**. Mã trên minh họa phép truy vấn, không cần học thuộc để đọc trên slide.

### Bước D — Kiểm tra và trả kết quả

Mã được kiểm tra bằng AST rồi chạy trong worker/sandbox có giới hạn. Giá trị thực thi được trình bày thành bảng và biểu đồ, kèm cách hiểu, nguồn và thông tin độ phủ.

Trang 9 hiển thị **PLX, VIC, HPG, MWG, HVN**. Đây là kết quả của truy vấn doanh thu năm 2024 trên snapshot trong slide, không phải xếp hạng theo giá cổ phiếu hay mọi tiêu chí kinh doanh.

**Phân biệt trang 8 và trang 9:** trang 8 giải thích cách nối từ ngữ với cột dữ liệu; trang 9 giải thích cách gom các thành phần thành yêu cầu có cấu trúc và thực thi yêu cầu đó.

Nguồn mã: `nlp/terms.py`, `nlp/schema_linking/catalog.py`, `nlp/frame.py`, `nlp/semantic_parser.py`, `nlp/codegen.py`.

## 4. Ba điểm tiền xử lý phải hiểu chắc

### 4.1. Báo cáo gốc cần được đưa về cùng quy ước

Chỉ tiêu có thể khác tên, mã, đơn vị hoặc loại báo cáo. Hệ thống ánh xạ chỉ tiêu theo mã và tên, chuẩn hóa kỳ, đọc số bằng `Decimal`, giữ thông tin hợp nhất/riêng lẻ và kiểm tra chất lượng.

`Decimal` hỗ trợ xử lý số thập phân ở bước chuẩn hóa. Các bảng phân tích sau đó vẫn có thể dùng kiểu số thực; không nên nói toàn bộ phép tính trong dự án đều chạy bằng `Decimal`.

**Provenance** là thông tin truy ngược: số liệu đến từ nguồn nào, kỳ nào, loại báo cáo nào và qua phép biến đổi nào. **Checksum** giúp kiểm tra byte của tệp có thay đổi hay không; tính đúng đắn của dữ liệu còn cần các kiểm tra nghiệp vụ.

### 4.2. Dòng tiền quý có thể phải tách từ số lũy kế

Ví dụ minh họa, không phải số liệu HPG:

| Số nguồn công bố | Giá trị | Dòng tiền của riêng quý |
|---|---:|---:|
| Lũy kế hết Q1 | 20 | Q1 = 20 |
| Lũy kế hết Q2 | 55 | Q2 = 55 − 20 = 35 |
| Lũy kế hết Q3 | 80 | Q3 = 80 − 55 = 25 |

Phép trừ phải giữ đúng doanh nghiệp, năm, loại báo cáo và cơ sở số liệu tương thích. Nếu thiếu kỳ lũy kế trước thì không thể tự xem giá trị kỳ này là dòng tiền riêng của quý.

Những khối toàn số 0 được nguồn dùng làm chỗ trống được nhận diện bằng quy tắc chất lượng. Một giá trị 0 hợp lệ vẫn là dữ liệu; giá trị thiếu cần được giữ là thiếu.

Nguồn mã: `data/normalize.py`, hàm `quarterize_cashflows`.

### 4.3. Chỉ tiêu dòng và chỉ tiêu tại thời điểm được tổng hợp khác nhau

| Nhóm | Ví dụ | Khi phải dựng số năm từ quý |
|---|---|---|
| Phát sinh trong kỳ | Doanh thu, lợi nhuận, dòng tiền | Cộng đủ bốn quý với dữ liệu phù hợp |
| Tại thời điểm | Tổng tài sản, nợ, vốn chủ | Lấy số cuối Q4 |

**Quy tắc ưu tiên:** dùng BCTC năm trên cùng cơ sở hợp nhất/riêng lẻ, ưu tiên bản đã kiểm toán. Các giá trị thiếu mới được thay bằng dữ liệu quý khi đáp ứng điều kiện. Metadata ghi rõ nguồn và trường hợp pha trộn nguồn.

Các tỷ số dùng phép chia có kiểm tra điều kiện. Theo công thức hiện có trong repo, ROE được tính từ lợi nhuận sau thuế chia vốn chủ của kỳ tương ứng, nhân 100; mẫu số không dương thì trả thiếu. Khi giải thích code, dùng đúng quy ước của dự án thay vì tự thay bằng một định nghĩa ROE khác.

Khi tính tăng trưởng, mã tìm đúng kỳ lịch: cùng kỳ năm trước hoặc quý liền trước. Dòng dữ liệu đứng ngay trước trong bảng có thể cách nhiều quý nếu thiếu báo cáo.

Nguồn mã: `data/features.py`, các hàm `build_analytics`, `select_annual_statements`, `build_annual`.

## 5. Vai trò của luật, Gemini và khung ngữ nghĩa

| Thành phần | Vai trò trong repo |
|---|---|
| Parser và QueryFrame | Nhận diện ý định, chỉ tiêu, mã/ngành, kỳ, điều kiện, số lượng và thứ tự |
| Nhánh luật | Sinh Pandas từ các thành phần mà parser đã hiểu |
| `llm_full` trong benchmark | Gemini sinh mã từ schema, từ điển và examples; được đánh giá riêng |
| Chế độ web `gemini` | Mọi câu hỏi được chấp nhận đều được gửi tới Gemini; vẫn giữ xử lý ngữ cảnh và ưu tiên kết quả luật khi parser nhận diện được yêu cầu tài chính |
| AST và sandbox | Kiểm soát cấu trúc mã và môi trường thực thi |

Điểm cần nhớ khi nói về kiến trúc: **sơ đồ trên slide là luồng chung**. Không cần khẳng định mọi nhánh đều sinh mã bằng cùng một cơ chế QueryFrame. Nhánh LLM nhận schema/quy tắc và trả cấu trúc có hành động, mã, thông điệp; nhánh luật sinh mã từ frame.

`configs/app.yaml` hiện đặt `default_method: gemini`. Vì vậy, câu “web chỉ gọi Gemini khi luật không hiểu” mô tả chế độ `hybrid`, không mô tả cấu hình web hiện tại.

Các hình nghiên cứu trên trang 3 giải thích nền tảng ý tưởng. Repo sử dụng Gemini qua API và có bộ luật riêng; không có căn cứ để nói nhóm đã huấn luyện lại các mô hình trong những hình đó.

## 6. Cơ sở nghiên cứu ở trang 3

| Công trình | Ý chính để hiểu slide | Liên hệ với đồ án |
|---|---|---|
| TAT-QA | Hỏi đáp tài chính cần kết hợp thông tin từ bảng và văn bản, kèm suy luận số | Câu trả lời cần gắn với bằng chứng dữ liệu |
| FinQA | Bài toán có chương trình suy luận số học làm lời giải có thể kiểm tra | Biểu diễn phép tính thành các bước thực thi |
| PAL | Mô hình ngôn ngữ tạo chương trình; trình thông dịch thực hiện tính toán | Tạo Pandas rồi thực thi để lấy kết quả |

Đối chiếu nguồn gốc: [TAT-QA, ACL 2021](https://aclanthology.org/2021.acl-long.254/), [FinQA, EMNLP 2021](https://aclanthology.org/2021.emnlp-main.300/), [PAL, ICML 2023](https://proceedings.mlr.press/v202/gao23f.html).

Không cần giải thích mọi khối nhỏ trong hình. Hãy chỉ ra ý tưởng mà nhóm vận dụng, rồi nối về pipeline tiếng Việt của chính đồ án.

## 7. Nhánh cảnh báo: biết đến đâu là đủ cho phần của bạn?

Nhánh này dùng cùng dữ liệu tài chính đã chuẩn hóa. Cấu hình hiện hành `risk_519_v3` sử dụng lịch sử chỉ tiêu bốn quý và chuỗi tín hiệu tám quý cho phần mẫu. Các tín hiệu gồm lỗ, CFO âm, nợ cao, biên lợi nhuận thấp, doanh thu giảm mạnh và dồn tích cao.

Mô hình cảnh báo được huấn luyện/chọn cấu hình offline. Trên web, ứng dụng nạp điểm và thông tin giải thích đã lưu. Mục tiêu hiện hành là khởi phát suy giảm ở quý tiếp theo theo định nghĩa lợi nhuận bốn quý gần nhất âm hoặc vốn chủ không dương, trên nhóm doanh nghiệp chưa suy giảm.

Ở phần 1–9, chỉ cần nói: **cùng dữ liệu được dùng cho truy vấn NLP và phân tích chuỗi để hỗ trợ cảnh báo**. Việc đánh giá mẫu tuần tự có cải thiện dự báo hay không thuộc phần thí nghiệm sau.

## 8. Từ vựng để trả lời ngắn, dễ hiểu

| Từ | Cách giải thích khi nói |
|---|---|
| Text-to-Pandas | Biến câu hỏi tự nhiên thành thao tác trên bảng bằng Pandas |
| Pandas/DataFrame | Thư viện Python và cấu trúc bảng để lọc, tính toán, sắp xếp dữ liệu |
| Schema/lược đồ | Tên bảng, cột, kiểu và ý nghĩa dữ liệu |
| Schema linking | Nối từ ngữ trong câu hỏi với các thành phần của lược đồ |
| QueryFrame/IR | Khung có cấu trúc ghi lại yêu cầu trước khi sinh truy vấn |
| AST | Cây cấu trúc cú pháp của chương trình, dùng để kiểm tra mã |
| Sandbox | Môi trường chạy mã có giới hạn quyền và tài nguyên |
| Snapshot | Bản dữ liệu được cố định cho lần xử lý/đánh giá |
| Provenance | Thông tin nguồn và quá trình tạo ra số liệu |
| CFO | Dòng tiền từ hoạt động kinh doanh |
| ROE | Tỷ suất lợi nhuận trên vốn chủ sở hữu |
| ICB | Hệ thống phân loại ngành dùng để liên kết và so sánh doanh nghiệp |
| Parquet | Định dạng bảng lưu theo cột, phù hợp cho việc đọc và phân tích dữ liệu |

## 9. Các câu hỏi dễ gặp

**1. Điểm NLP nằm ở đâu nếu phép tính là Pandas?**

Ở bước hiểu câu hỏi: nhận diện chỉ tiêu, kỳ, mã/ngành, điều kiện, thứ tự, số lượng và ngữ cảnh. Một phép lọc/xếp hạng chạy đúng vẫn có thể trả sai yêu cầu nếu hiểu nhầm các thành phần này.

**2. Vì sao chọn Pandas?**

Dữ liệu và pipeline hiện có được biểu diễn bằng DataFrame. Pandas thuận tiện cho lọc, tổng hợp, xếp hạng và tính chỉ tiêu. Điểm cần đánh giá là chương trình có bảo toàn yêu cầu và tạo ra kết quả đúng hay không.

**3. Chạy được trong sandbox có nghĩa là trả lời đúng không?**

Sandbox kiểm soát việc thực thi. Độ đúng ngữ nghĩa còn cần bộ chấm và đối chiếu hành động, kỳ, chỉ tiêu, tập dòng, giá trị và thứ tự. Ví dụ mã lọc năm 2023 vẫn có thể chạy được dù người dùng hỏi 2024.

**4. Có cần huấn luyện Gemini không?**

Repo gọi Gemini qua API, cung cấp schema, từ điển, quy tắc và ví dụ tùy phương pháp. Mô hình cảnh báo tài chính là một phần huấn luyện offline riêng.

**5. Vì sao 519 doanh nghiệp nhưng phần độ phủ lại có 504/509?**

519 là quy mô toàn snapshot. Dòng 504/509 trong ví dụ xếp hạng nói về bảng năm 2024 và chỉ tiêu đang hỏi: 509 hàng doanh nghiệp trong phạm vi bảng năm đó, 504 có đủ giá trị phù hợp. Không diễn giải 504/509 thành tỷ lệ đúng của mô hình.

**6. Tại sao HPG có số doanh thu khác nhau ở trang 7 và trang 9?**

Trang 7 hiển thị riêng quý 4/2025, còn trang 9 xếp hạng năm 2024. Luôn đọc kèm doanh nghiệp, kỳ và đơn vị.

**7. Nhóm đóng góp gì so với các nghiên cứu tham khảo?**

Đóng góp được trình bày ở đây là triển khai và đánh giá một hệ thống tích hợp cho tiếng Việt và dữ liệu doanh nghiệp Việt Nam: chuẩn hóa dữ liệu, liên kết miền tài chính, xử lý ngữ cảnh, thực thi có kiểm soát và trình bày căn cứ. Phần 1–9 chưa đưa ra bằng chứng vượt các công trình gốc trên cùng benchmark.

**8. Dữ liệu có cập nhật theo thời gian thực không?**

Ví dụ trong slide gắn với snapshot đến 2025Q4. Các truy vấn đọc dữ liệu đã chuẩn bị. Kỳ cảnh báo 2026Q1 cũng cần được giới thiệu là kỳ của snapshot minh họa.

**9. Có phải chatbot đang đọc PDF báo cáo trực tiếp khi người dùng hỏi?**

Luồng truy vấn trong repo chạy trên các bảng đã chuẩn hóa. Ảnh BCTC ở slide 5 minh họa nguồn dữ liệu và nhu cầu chuẩn hóa; không đủ để khẳng định có bước OCR/đọc PDF diễn ra trong mỗi lượt chat.

**10. Điểm cảnh báo 0,004 trên thẻ HPG có phải xác suất 0,4% không?**

Nên gọi đó là điểm mô hình dùng để xếp hạng và so với ngưỡng. Việc đọc thành xác suất cần có đánh giá hiệu chỉnh xác suất; phần trình bày này không đưa ra đánh giá đó.

## 10. Mạch cần nhớ khi đứng nói

**Bài toán → ý tưởng nghiên cứu → kiến trúc → dữ liệu đáng tin cậy → bảng và đặc trưng → giao diện dữ liệu → nối ngôn ngữ với cột → khung ngữ nghĩa và kết quả.**

Ba câu tự kiểm tra trước khi trình bày:

1. Tôi có giải thích được vì sao phải tách dòng tiền lũy kế thành quý không?
2. Tôi có tách được schema linking, QueryFrame và thực thi Pandas thành ba vai trò khác nhau không?
3. Tôi có đi được từ câu Top 5 năm 2024 đến phép lọc, sắp xếp và kết quả trên slide không?
