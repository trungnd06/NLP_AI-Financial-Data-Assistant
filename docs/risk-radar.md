# Radar rủi ro doanh nghiệp

Radar nằm trên bảng xếp hạng ở trang **Cảnh báo sớm**. Thành phần dùng SVG thuần, không cần thư viện biểu đồ bổ sung, không gọi LLM hoặc chạy lại mô hình.

## Dữ liệu và mức hiển thị

`/api/risk` bổ sung mảng `radar_companies` gồm toàn bộ danh mục, độc lập với tham số `top` và giới hạn bảng kết quả. Trạng thái `scored` có điểm hữu hạn trong [0, 1]; `distressed` đang suy giảm; `unscored` chưa có điểm. Hai trạng thái sau hiển thị trong danh sách riêng, không được gán điểm dự báo hoặc đưa vào vòng rủi ro.

Với ngưỡng cảnh báo `t` đã chọn trên validation, các mốc hiển thị là:

| Mức | Khoảng điểm |
|---|---|
| Rất thấp | 0 ≤ điểm < 0,3t |
| Thấp | 0,3t ≤ điểm < 0,6t |
| Trung bình | 0,6t ≤ điểm < t |
| Cao | t ≤ điểm < t + 0,5(1 − t) |
| Rất cao | t + 0,5(1 − t) ≤ điểm ≤ 1 |

Đây là quy tắc trình bày: thêm mức rất thấp bằng cách tách vùng thấp cũ; không thay mô hình, ngưỡng `alert` hoặc kết quả đánh giá. Bảng, thẻ doanh nghiệp và radar dùng chung hàm phân mức. Điểm là xếp hạng tương đối, không phải xác suất đã hiệu chỉnh hoặc bảo đảm an toàn.

Năm vòng có cùng bề rộng để dễ đọc. Điểm được ánh xạ tuyến tính trong từng khoảng trên, không lấy bán kính bằng điểm thô. Góc biểu thị nhóm ngành và sắp theo mã; không biểu thị một chỉ tiêu rủi ro khác. Bố trí được tính từ toàn bộ dữ liệu một lần nên không nhảy vị trí khi lọc. Các điểm bằng 0 được đặt cách tâm một khoảng tối thiểu nhỏ trong vùng rất thấp để có thể thao tác.

## Tương tác

- Nút +/− và cuộn chuột: zoom 1–6 lần, giữ vị trí dưới con trỏ khi cuộn; nút toàn cảnh đặt lại.
- Kéo chuột hoặc chạm-kéo: di chuyển radar.
- Ngay khi zoom lớn hơn toàn cảnh, mã của các điểm đang hiển thị tự xuất hiện. Chữ và ký hiệu giữ kích thước trên màn hình để dễ đọc; về toàn cảnh sẽ ẩn mã thường, giữ mã đang hover/chọn.
- Rê chuột/focus: hiện thông tin; chọn điểm hoặc doanh nghiệp trong danh sách: đánh dấu và mở thẻ có nút **Mở hồ sơ**.
- Tìm theo mã/tên (hỗ trợ không dấu); lọc ngành và mức. Bộ lọc ngành đồng bộ với bảng xếp hạng.
- Danh sách ưu tiên hiển thị toàn bộ kết quả phù hợp, có thể cuộn. Doanh nghiệp đang suy giảm được ưu tiên riêng.
- Có trạng thái không khớp bộ lọc, thao tác bàn phím và Escape đóng thẻ.

Màu nền chuyển mượt xanh dương → cyan → vàng → cam → đỏ, độ đục 100%, bốn đường tròn bên trong và viền ngoài chia năm mức. Hiệu ứng tia quét quay, 12 vệt sao băng mờ chạy lệch nhịp trên sáu dải nền trắng quanh radar (không bắt chuột; vùng tròn dữ liệu bị chặn bằng mask đồng bộ zoom/kéo/thay đổi kích thước), xuất hiện điểm, hover/focus, nhịp sáng tối đa tám điểm rủi ro cao và vòng nhấn điểm được chọn chạy ở trình duyệt; tắt chuyển động khi hệ điều hành bật giảm chuyển động. Chủ đề sáng/tối dùng cùng biến giao diện.

## File và kiểm tra

- `app/static/risk-radar.js`: phân mức, bố trí và tương tác SVG.
- `app/static/risk-radar.css`: màu sắc, hiệu ứng, responsive, giảm chuyển động.
- `app/static/app.js`, `index.html`: tích hợp và tải tài nguyên.
- `app/server.py`: dữ liệu đầy đủ cho radar.

```powershell
node tests/app/test_risk_radar.cjs
python -m pytest -q tests/app/test_risk_radar_api.py
```

Kiểm tra thủ công: vào Cảnh báo sớm, đối chiếu tổng doanh nghiệp, chọn từng mức, tìm mã, lọc ngành từ cả hai vị trí, zoom/kéo, mở hồ sơ, xem trên màn hình nhỏ và chủ đề tối. Không cần chạy notebook hay benchmark để dùng radar.
