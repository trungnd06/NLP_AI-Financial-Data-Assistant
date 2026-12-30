# Trang bổ sung: đối chứng lịch sử tài chính

**PDF:** `AI_Financial_Assistant_LaTeX_INTER_v3_with_experiments.pdf`, trang 25/32, số chân slide 22/26; đặt ngay sau “Ablation: giá trị dự báo của lịch sử tài chính nhiều quý”.

## Lời dẫn, khoảng 35–45 giây

Để giải thích kết quả vừa rồi, nhóm đối chiếu các cấu hình trên cùng tập test gồm 1.216 cửa sổ của 455 doanh nghiệp, với 33 ca khởi phát. P0 là luật lỗ quý gần nhất; B0 dùng các chỉ tiêu quý gần nhất; B1 sử dụng lịch sử bốn quý; B2 bổ sung mẫu tuần tự phổ biến.

Đối chứng quan trọng nhất là B1 với B0: cùng họ mô hình hồi quy logistic, PR-AUC tăng từ 0,111 lên 0,263. Chênh lệch là 0,152, khoảng tin cậy 95% từ 0,041 đến 0,275, nằm hoàn toàn trên 0. Kết quả này củng cố việc sử dụng lịch sử nhiều quý.

Với B2 so với B1, điểm tăng thêm 0,016 nhưng khoảng tin cậy chứa 0. Vì vậy, chưa đủ bằng chứng khẳng định thêm mẫu phổ biến cải thiện PR-AUC trên tập test này.

## Cách đọc và phạm vi kết luận

- PR-AUC trong dự án được tính bằng `average_precision_score`; cao hơn nghĩa là chất lượng xếp hạng theo chỉ số này tốt hơn. Đây không phải tỷ lệ câu trả lời đúng hay accuracy phân loại.
- So sánh B1−B0 giúp đối chiếu 4 quý với quý gần nhất trong cùng họ mô hình và giao thức chọn tham số. Không khẳng định mọi siêu tham số của hai mô hình giống nhau.
- B1−P0 = +0,194, KTC 95% [+0,092; +0,337], bổ sung đối chứng với luật đơn giản. Hai cấu hình này khác cả loại mô hình và đầu vào.
- KTC được lấy từ kết quả bootstrap ghép cặp đã lưu: 1.000 lần, lấy mẫu theo doanh nghiệp, dùng cùng mẫu được lấy lại cho hai cấu hình. Không suy KTC của hiệu số bằng cách trừ hai KTC riêng lẻ.
- B2−B1 = +0,016, KTC [−0,020; +0,053]. KTC chứa 0 nghĩa là chưa xác nhận cải thiện; không chứng minh hai mô hình có hiệu quả bằng nhau.
- Chỉ 33 ca dương tính trong tập test nên cần đọc cả độ bất định. Giữ nguyên phạm vi backtest hồi cứu của bộ risk_519_v3; không diễn giải kết quả như quan hệ nhân quả hoặc hiệu quả chắc chắn trên dữ liệu tương lai.

## Nguồn số liệu và cách dựng

Nguồn là các tệp đã có trong `evaluation/results/risk_519_v3/final/`: `risk_metrics.csv`, `ablation_deltas.csv`, `manifest.json`; đối chiếu registry trong `artifacts/manifests/risk_519_v3/comparison_registry.json`. Bản kết quả gốc được đọc từ checkout cục bộ có sẵn của dự án.

Các số dùng để dựng trang và SHA-256 tệp nguồn được giữ trong `risk_history_experiment.json`. `scripts/add_risk_history_slide.py` chỉ đọc số đã lưu, dựng trang và cập nhật số chân slide từ /25 sang /26. Không chạy lại huấn luyện, khai phá, chấm điểm, bootstrap hay LLM.
