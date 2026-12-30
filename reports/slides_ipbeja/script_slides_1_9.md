# Script thuyết trình — 9 trang đầu PDF mới

**Bản áp dụng:** `AI_Financial_Assistant_LaTeX_INTER_v3.pdf`, 31 trang.

**Phạm vi đã xác nhận:** từ trang bìa đến trang 9 PDF, “Biểu diễn trung gian: liên kết câu hỏi với lược đồ dữ liệu”. Bao gồm trang **DEMO 1**. Không đếm theo số 01/25–09/25 ở chân slide.

**Thời lượng gợi ý:** khoảng 7–8 phút. Các mốc dưới đây cộng khoảng 7 phút 20 giây; hãy bấm giờ khi tập và điều chỉnh theo tốc độ nói. Chỉ đọc phần **Lời nói**, còn **Cần hiểu** và **Thao tác** dùng để chuẩn bị.

Đọc thêm [giải thích tổng quan hệ thống và câu hỏi thường gặp](system_overview_for_presenter.md).

| Trang PDF | Số ở chân slide | Nội dung | Thời gian gợi ý |
|---|---|---|---:|
| 1 | Bìa | Trợ lý phân tích tài chính tiếng Việt | 25 giây |
| 2 | 01/25 | Định vị bài toán NLP | 40 giây |
| 3 | 02/25 | Cơ sở nghiên cứu | 50 giây |
| 4 | 03/25 | Kiến trúc trợ lý | 60 giây |
| 5 | 04/25 | Chuẩn hóa báo cáo tài chính | 65 giây |
| 6 | 05/25 | Bảng dữ liệu và đặc trưng | 60 giây |
| 7 | DEMO 1 | Danh sách và hồ sơ doanh nghiệp | 35 giây |
| 8 | 06/25 | Schema linking | 45 giây |
| 9 | 07/25 | Biểu diễn trung gian và kết quả | 60 giây |

## Trang 1 — Trợ lý phân tích tài chính tiếng Việt

**Cần hiểu:** sản phẩm có nhánh truy vấn NLP và nhánh hỗ trợ cảnh báo; hai nhánh dùng chung dữ liệu tài chính đã chuẩn hóa.

**Lời nói:**

Kính chào thầy/cô và các bạn. Nhóm em xin trình bày đồ án Trợ lý phân tích tài chính tiếng Việt.

Hệ thống cho phép người dùng đặt câu hỏi tự nhiên, chuyển yêu cầu thành truy vấn Pandas và nhận kết quả từ dữ liệu doanh nghiệp. Ngoài ra, cùng dữ liệu này được sử dụng để phân tích chuỗi tín hiệu và hỗ trợ cảnh báo tài chính.

Trong phần đầu, em sẽ giới thiệu bài toán, nền tảng nghiên cứu, cách chuẩn bị dữ liệu và quá trình chuyển câu hỏi thành kết quả có thể kiểm chứng.

**Chuyển slide:** Trước hết, nhóm định vị bài toán NLP như sau.

## Trang 2 — Định vị bài toán: truy vấn dữ liệu bảng bằng tiếng Việt

**Cần hiểu:** phần khó là giữ đúng yêu cầu khi chuyển từ câu tự nhiên sang phép tính.

**Thao tác:** chỉ vào dòng “Câu hỏi tiếng Việt → phân tích ngữ nghĩa → truy vấn thực thi”.

**Lời nói:**

Bài toán của nhóm là truy vấn dữ liệu bảng bằng tiếng Việt. Ví dụ, khi người dùng hỏi “Top 5 doanh nghiệp có doanh thu cao nhất năm 2024”, hệ thống cần hiểu đúng chỉ tiêu doanh thu, kỳ năm 2024, thứ tự giảm dần và số lượng năm kết quả.

Từ các thành phần đó, hệ thống tạo truy vấn để lọc và tính toán trên dữ liệu thực. Phạm vi chức năng gồm tra cứu, so sánh, xếp hạng và phân tích xu hướng.

Mục tiêu chính là bảo toàn các ràng buộc của câu hỏi và cho người dùng kiểm tra được kết quả, cách hiểu và nguồn số liệu.

**Chuyển slide:** Cách tiếp cận này có liên hệ với các hướng nghiên cứu về hỏi đáp tài chính và sinh chương trình.

## Trang 3 — Cơ sở nghiên cứu: suy luận số học và sinh chương trình

**Cần hiểu:** đây là các ý tưởng tham khảo. Không trình bày hình mô hình nghiên cứu như mô hình mà nhóm đã tự huấn luyện.

**Thao tác:** chỉ ba hình theo thứ tự TAT-QA → FinQA → PAL; không đọc các chữ nhỏ trong hình.

**Lời nói:**

Trên slide là ba hướng nghiên cứu liên quan. TAT-QA đề cập việc trả lời câu hỏi tài chính bằng thông tin từ cả bảng và văn bản. FinQA có các chương trình suy luận để thể hiện quá trình tính toán. PAL sử dụng mô hình ngôn ngữ để tạo chương trình, rồi giao bước thực hiện phép tính cho trình thông dịch.

Nhóm vận dụng nguyên tắc chung: hiểu câu hỏi, biểu diễn yêu cầu thành cấu trúc hoặc chương trình, thực thi và trả lại kết quả có căn cứ.

Trong đồ án, hướng này được triển khai cho tiếng Việt, dữ liệu doanh nghiệp Việt Nam và hội thoại có ngữ cảnh, với Pandas làm công cụ xử lý bảng.

**Chuyển slide:** Kiến trúc tổng thể của trợ lý được tổ chức thành năm bước.

*Nguồn để tra cứu, không đọc thành tiếng:* [TAT-QA](https://aclanthology.org/2021.acl-long.254/), [FinQA](https://aclanthology.org/2021.emnlp-main.300/), [PAL](https://proceedings.mlr.press/v202/gao23f.html).

## Trang 4 — Kiến trúc trợ lý: từ ngôn ngữ đến kết quả có căn cứ

**Cần hiểu:** hiểu yêu cầu, tạo mã, kiểm soát thực thi và trình bày kết quả là các vai trò riêng.

**Thao tác:** chỉ lần lượt năm khối từ trái sang phải; sau đó chỉ lớp dữ liệu bên dưới.

**Lời nói:**

Đầu tiên, hệ thống tiếp nhận câu hỏi cùng ngữ cảnh hội thoại và phạm vi kết quả đang xét.

Ở bước hiểu ngữ nghĩa, hệ thống nhận diện chỉ tiêu, kỳ, doanh nghiệp và các ràng buộc. Khối sinh truy vấn hỗ trợ bộ luật hoặc mô hình ngôn ngữ để tạo mã Pandas phù hợp.

Mã được kiểm tra cấu trúc cú pháp, sau đó chạy trong tiến trình có giới hạn. Kết quả thực thi được chuyển thành bảng, biểu đồ, phần giải thích và thông tin nguồn.

Các bước này dùng chung bảng tài chính quý và năm đã chuẩn hóa. Nhánh cảnh báo cũng sử dụng lớp dữ liệu đó để phân tích lịch sử và chuỗi tín hiệu. Khi người dùng hỏi trên web, hệ thống sử dụng các dữ liệu và artifact đã chuẩn bị.

**Chuyển slide:** Để truy vấn có ý nghĩa, trước tiên dữ liệu báo cáo phải được chuẩn hóa đúng.

**Nếu được hỏi về Gemini:** cấu hình web hiện mặc định gọi Gemini ở mỗi câu hỏi được chấp nhận; những truy vấn tài chính parser đã nhận diện vẫn được xử lý bằng kết quả luật để giữ ràng buộc. `llm_full` trong benchmark là phương pháp đánh giá sinh mã riêng. Không cần đưa chi tiết này vào lời nói chính nếu chưa được hỏi.

## Trang 5 — Tiền xử lý 1/2: chuẩn hóa báo cáo tài chính quý

**Cần hiểu:** dòng tiền lũy kế và dòng tiền riêng của quý là hai đại lượng khác nhau.

**Thao tác:** chỉ ảnh báo cáo gốc, bảng ba loại dòng tiền, rồi công thức tách quý. Không đọc toàn bộ các con số trong bảng.

**Lời nói:**

Dữ liệu của nhóm gồm 519 doanh nghiệp, với 9.489 quan sát doanh nghiệp–quý trong giai đoạn 2021Q1 đến 2025Q4. Số liệu tài chính được thu thập từ CafeF, còn phân ngành ICB lấy từ VNDirect.

Nhóm lưu dữ liệu gốc cùng URL và checksum, sau đó ánh xạ chỉ tiêu theo mã và tên, chuẩn hóa số, kỳ và đơn vị, đồng thời phân biệt báo cáo hợp nhất với riêng lẻ.

Một xử lý quan trọng là tách dòng tiền quý từ số lũy kế. Chẳng hạn, lũy kế hết quý hai là 55 và hết quý một là 20 thì dòng tiền riêng quý hai là 35. Hai số phải cùng doanh nghiệp, cùng năm và cùng loại báo cáo.

Sau các kiểm tra chất lượng, dữ liệu được lưu thành bảng Parquet có phiên bản và thông tin truy xuất nguồn.

**Chuyển slide:** Từ dữ liệu đã chuẩn hóa, bước tiếp theo là tổ chức bảng và xây dựng các đặc trưng.

**Lưu ý:** 55, 20 và 35 là ví dụ để giải thích công thức, không phải các giá trị HPG trên hình. Nếu muốn nói ngắn hơn, chỉ đọc công thức trên slide.

## Trang 6 — Tiền xử lý 2/2: biểu diễn dữ liệu và xây dựng đặc trưng

**Cần hiểu:** bảng quý/năm và cách tổng hợp chỉ tiêu dòng/chỉ tiêu tại thời điểm.

**Thao tác:** chỉ bảng nguồn số liệu năm phía trên bên trái, biểu đồ quý phía dưới và phần giải thích bên phải.

**Lời nói:**

Hệ thống tổ chức dữ liệu thành bảng quý và bảng năm. Trong bảng quý, mỗi dòng tương ứng với một doanh nghiệp tại một quý. Bảng năm ưu tiên số liệu từ báo cáo tài chính năm, đặc biệt là bản đã kiểm toán.

Khi phải dựng dữ liệu năm từ báo cáo quý, các chỉ tiêu phát sinh trong kỳ như doanh thu và lợi nhuận được cộng đủ bốn quý. Tổng tài sản, nợ và vốn chủ là các giá trị tại thời điểm nên lấy cuối quý bốn.

Từ đó, nhóm xây dựng các tỷ số và mức tăng trưởng. Phép chia kiểm tra mẫu số, còn độ trễ phải tìm đúng quý cần so sánh để việc thiếu một báo cáo không làm lệch kỳ. Các bảng và đặc trưng này phục vụ cả trợ lý lẫn cảnh báo.

**Chuyển slide:** Trên ứng dụng, lớp dữ liệu này được thể hiện qua danh sách và hồ sơ doanh nghiệp.

## Trang 7 — DEMO 1: khám phá dữ liệu doanh nghiệp và chuỗi chỉ tiêu

**Cần hiểu:** giao diện cho phép đi từ tập doanh nghiệp đến một trường hợp cụ thể trên cùng dữ liệu.

**Thao tác:** chỉ bảng danh sách bên trái → hồ sơ HPG bên phải → biểu đồ lịch sử. Nếu có demo trực tiếp, có thể mở HPG và chỉ các vùng tương ứng; không cần thao tác thêm để đọc slide này.

**Lời nói:**

Đây là giao diện khám phá dữ liệu. Người dùng có thể tìm mã, lọc theo ngành và mở hồ sơ một doanh nghiệp từ danh sách.

Ví dụ ở bên phải là HPG. Trang hồ sơ hiển thị các chỉ tiêu tài chính, biểu đồ doanh thu và lợi nhuận theo thời gian, cùng thẻ cảnh báo. Từ hồ sơ, người dùng cũng có thể chuyển sang trợ lý để hỏi tiếp về doanh nghiệp đang xem.

Điểm chính là danh sách, biểu đồ và câu trả lời của trợ lý đều sử dụng cùng lớp dữ liệu đã chuẩn hóa.

**Chuyển slide:** Để hỏi bằng tiếng Việt trên lớp dữ liệu đó, hệ thống cần liên kết cách diễn đạt với lược đồ bảng.

## Trang 8 — Liên kết lược đồ: từ cách diễn đạt đến chỉ tiêu tài chính

**Cần hiểu:** schema linking nối ngôn ngữ với cột/bảng; nó không chỉ là tìm một từ trong câu.

**Thao tác:** đọc câu Top 5, chỉ “doanh thu” và dòng chỉ tiêu trong từ điển, rồi chỉ các trường kỳ/Top k/thứ tự trong ảnh bên phải.

**Lời nói:**

Xét câu “Top 5 doanh nghiệp có doanh thu cao nhất năm 2024”. Cụm “doanh thu” cần được liên kết với cột doanh thu trong dữ liệu. Những cách gọi cùng nghĩa được đưa về cùng một chỉ tiêu.

Đồng thời, “năm 2024” xác định kỳ, “Top 5” xác định số lượng, còn “cao nhất” xác định thứ tự giảm dần. Các thành phần này được giữ riêng để bảo toàn yêu cầu.

Đây là vai trò của schema linking: tạo cầu nối giữa ngôn ngữ người dùng và các thành phần dữ liệu mà chương trình có thể thực thi. Nhờ vậy, người dùng có thể hỏi bằng cách diễn đạt tự nhiên mà không cần biết tên cột trong bảng.

**Chuyển slide:** Khi các thành phần đã được nhận diện, chúng được kết hợp thành một biểu diễn trung gian để tạo truy vấn.

## Trang 9 — Biểu diễn trung gian: liên kết câu hỏi với lược đồ dữ liệu

**Cần hiểu:** đi được từ câu hỏi → trường trong frame → thao tác Pandas → kết quả trên hình.

**Thao tác:** chỉ khung “Cách hiểu” ở bên trái, sau đó chỉ năm cột kết quả bên phải.

**Lời nói:**

Với cùng câu hỏi vừa rồi, khung ngữ nghĩa ghi rõ: ý định là xếp hạng, chỉ tiêu là doanh thu, kỳ là năm 2024, lấy năm kết quả và sắp theo thứ tự giảm dần.

Từ yêu cầu đó, phép truy vấn cần chọn bảng năm, lọc dữ liệu năm 2024, lấy các doanh nghiệp có doanh thu phù hợp, sắp xếp giảm dần và chọn năm dòng đầu. Kết quả trên snapshot trong slide là PLX, VIC, HPG, MWG và HVN.

Người dùng có thể đối chiếu câu đã hiểu với mã, bảng kết quả và biểu đồ. Phần giả định cũng cho biết độ phủ dữ liệu của đúng năm và chỉ tiêu đang xét.

Qua ví dụ này, nhóm minh họa cách chuyển một yêu cầu tiếng Việt thành phép tính và kết quả có thể kiểm tra lại.

**Bàn giao phần tiếp theo:** Em đã trình bày nền tảng dữ liệu và luồng xử lý một câu hỏi xếp hạng. Sau đây, em xin mời bạn tiếp theo trình bày các yêu cầu tổ hợp nhiều ràng buộc và phần đánh giá hệ thống.

## Phiên bản nhắc nhanh trước khi lên nói

1. **Bìa:** giới thiệu hệ thống, hai nhánh và phạm vi phần của mình.
2. **Bài toán:** hiểu đúng chỉ tiêu, kỳ, điều kiện, thứ tự và số lượng.
3. **Nghiên cứu:** bằng chứng dữ liệu → chương trình → thực thi.
4. **Kiến trúc:** hỏi → hiểu → sinh mã → kiểm tra/chạy → trả lời.
5. **Chuẩn hóa:** đúng số, đơn vị, kỳ, loại báo cáo; tách lũy kế thành quý.
6. **Đặc trưng:** bảng quý/năm; chỉ tiêu dòng cộng, chỉ tiêu thời điểm lấy cuối kỳ.
7. **Demo dữ liệu:** danh sách → HPG → lịch sử → hỏi tiếp.
8. **Schema linking:** nối cách gọi với cột; tách kỳ, Top k, thứ tự.
9. **Biểu diễn trung gian:** gom yêu cầu → chọn bảng/lọc/sắp/lấy Top 5 → đối chiếu kết quả.

**Câu chốt để nhớ:** “Ngôn ngữ xác định yêu cầu; chương trình thực hiện phép tính; dữ liệu và nguồn giúp kiểm tra câu trả lời.”
