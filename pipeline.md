# Pipeline theo module và notebook

Pipeline hiện tại dùng snapshot `features_519_v2`, mô hình `risk_519_v3` và benchmark `benchmark`. Notebook điều phối và trình bày; mã nghiệp vụ dùng chung nằm trong `src/financial_assistant/`.

## Thứ tự thực hiện

| Bước | Notebook | Công việc | Đầu ra chính |
| --- | --- | --- | --- |
| 00 | [Môi trường](notebooks/00_setup.ipynb) | Kiểm tra Python, package, đường dẫn và kernel | Báo cáo môi trường |
| 01 | [Thu thập](notebooks/01_collect_data.ipynb) | Tải hoặc phát lại snapshot CafeF/VNDirect | Dữ liệu thô, metadata và checksum |
| 02 | [Chuẩn hóa](notebooks/02_clean_standardize.ipynb) | Đơn vị, kỳ, báo cáo hợp nhất/riêng lẻ, ô thiếu | Bảng tài chính chuẩn hóa |
| 03 | [Đặc trưng](notebooks/03_features.ipynb) | Tạo bảng quý/năm, tỷ số, tăng trưởng và lineage | `features_519_v2` |
| 04 | [Benchmark NLP](notebooks/04_nlp_benchmark.ipynb) | Xây câu hỏi, đáp án và các tập nguồn | Bộ câu hỏi, gold, manifest |
| 05 | [Text-to-Pandas](notebooks/05_text_to_pandas.ipynb) | QueryFrame, bộ luật, LLM và sandbox | Dự đoán và kết quả thực thi |
| 06 | [Dữ liệu rủi ro](notebooks/06_risk_dataset.ipynb) | Cửa sổ, nhãn, điều kiện thời gian và chia tập | Dataset huấn luyện/validation/test |
| 07 | [Khai phá mẫu](notebooks/07_pattern_mining.ipynb) | Mã hóa trạng thái và khai phá mẫu tuần tự | Encoder, mẫu chung/theo ngành |
| 08 | [Chọn mô hình](notebooks/08_model_selection.ipynb) | So sánh cấu hình trên validation | Mô hình và ngưỡng được chọn |
| 09 | [Đánh giá](notebooks/09_final_evaluation.ipynb) | Kết quả cuối, bootstrap và ablation | Bảng đánh giá và điểm suy luận |
| 10 | [Trợ lý](notebooks/10_assistant_demo.ipynb) | Gọi service dùng chung với web | Câu trả lời, bảng và nguồn |
| 11 | [Xuất báo cáo](notebooks/11_report_export.ipynb) | Xuất bảng/hình từ kết quả đã lưu | Tài liệu sinh cục bộ trong `reports/` |
| 12 | [Hội thoại](notebooks/12_conversation.ipynb) | Kế thừa mã, chỉ tiêu, kỳ; quản lý phiên | Ví dụ hội thoại và cách ly phiên |
| 13 | [Ngữ cảnh kết quả](notebooks/13_result_context.ipynb) | Hỏi tiếp trên bảng hoặc nhóm công ty | Tham chiếu kết quả có kiểm soát |

## Dữ liệu 00–03

Lần đầu cần mạng và thời gian tải dữ liệu. Các lần phát lại dùng snapshot cục bộ, không ghi đè phiên bản đã đóng băng.

```powershell
python scripts/build_reference.py --allow-network
python scripts/collect_data.py --config configs/data_market.yaml --allow-network
python scripts/normalize_data.py --config configs/normalization_market.yaml
python scripts/collect_annual.py --allow-network
python scripts/normalize_annual.py
python scripts/build_features.py
```

Với snapshot đã có, bỏ `--allow-network` để kiểm checksum và phát lại nguồn. Đọc [quy tắc dữ liệu](docs/data_pipeline_00_02.md) trước khi đổi cấu hình hoặc chính sách chuẩn hóa.

## NLP và đánh giá

```powershell
python scripts/evaluate_benchmark.py --robustness
python scripts/plot_benchmark_comparison.py
```

Lệnh đầu chạy bộ luật; lệnh sau vẽ lại từ kết quả đã lưu, không gọi API. Để tạo lần đo Gemini mới, cấu hình khóa rồi chạy rõ:

```powershell
python scripts/evaluate_gemini.py --robustness --allow-network --run-id new_run
```

Không chạy lại LLM chỉ để mở web hoặc xem biểu đồ. Runner có checkpoint và kiểm tra hợp đồng code/model/dữ liệu; thay code suy luận phải tạo run-id mới. Các bộ cũ vẫn được giữ làm đầu vào và căn cứ tái lập, không gộp điểm của chúng với bộ hiện hành. Xem [benchmark](docs/benchmark.md).

## Cảnh báo 06–09

```powershell
python scripts/run_risk_pipeline.py --config configs/risk_v3.yaml
python scripts/analyze_pattern_redundancy.py --config configs/risk_v3.yaml
```

Fit ngưỡng, tiền xử lý và khai phá mẫu trên train; chọn cấu hình/ngưỡng cảnh báo bằng validation. Test dùng phép chia theo thời gian và bootstrap theo doanh nghiệp. Do ngày khả dụng là proxy +45 ngày, kết quả thuộc backtest hồi cứu. Giao thức `risk.yaml` cũ được giữ để tái lập, còn app phục vụ `risk_v3.yaml`. Xem [định nghĩa nhãn và số liệu](docs/risk_v3.md).

## Web và tài liệu

```powershell
python app/server.py
python scripts/export_report.py
```

Web chỉ đọc artifact đã lưu. `export_report.py` tạo bảng/hình cục bộ; nguồn LaTeX và slide không được đưa lên GitHub. Hai PDF nộp bài nằm trong `report+slide/`.

- Đổi giao diện: sửa `app/static/`, chạy kiểm tra UI; không cần huấn luyện.
- Đổi NLP/hội thoại: sửa module tương ứng, chạy kiểm thử và đánh giá với bộ phù hợp.
- Đổi nguồn/công thức/nhãn: tạo phiên bản mới, chạy lại các bước phụ thuộc; không ghi đè snapshot đã đo.
- Đổi dữ liệu deploy: tạo gói runtime/release mới và cập nhật URL cùng checksum theo [Render](docs/render-free.md).

## Kiểm tra

```powershell
python -m ruff check src app scripts tests
python -m ruff format --check src app scripts tests
python -m pytest -q
npm test
```

Có thể kiểm tra một notebook bằng `python scripts/check_notebooks.py 12`. Script này chạy kernel mới và lưu bản đã chạy ở thư mục kết quả cục bộ. Các notebook thu thập/chuẩn hóa được chặn HTTP trong chế độ kiểm tra; những bước khác có thể tốn thời gian hoặc dùng API theo cấu hình.
