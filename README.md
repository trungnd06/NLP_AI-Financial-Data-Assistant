<div align="center">

<img src="docs/assets/readme-header.svg" width="100%" alt="AI Financial Data Assistant: hỏi báo cáo tài chính bằng tiếng Việt, kiểm chứng bằng dữ liệu" />

<p>
  <a href="https://ai-financial-assistant-us.onrender.com/">🌐 Mở ứng dụng</a> ·
  <a href="https://drive.google.com/file/d/1Eg2rttxG-O17mAnYbfw5IkEZenZ0jJ4V/view?usp=drive_link">▶ Video demo</a> ·
  <a href="report+slide/report.pdf">📄 Báo cáo ACL</a> ·
  <a href="report+slide/AI_Financial_Assistant_LaTeX_INTER_v3_with_experiments.pdf">📽 Slide</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.10%E2%80%933.13-3776AB?logo=python&amp;logoColor=white" alt="Python 3.10 đến 3.13" />
  <img src="https://img.shields.io/badge/FastAPI-Web_API-009688?logo=fastapi&amp;logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Pandas-Text_to_Data-150458?logo=pandas&amp;logoColor=white" alt="Pandas" />
  <img src="https://img.shields.io/badge/Gemini-API-8E75B2?logo=googlegemini&amp;logoColor=white" alt="Gemini API" />
  <img src="https://img.shields.io/badge/scikit--learn-Risk_models-F7931E?logo=scikitlearn&amp;logoColor=white" alt="scikit-learn" />
</p>

<img src="docs/assets/hero-3d.png" width="1100" alt="Minh họa 3D: báo cáo và cơ sở dữ liệu kết nối với hội thoại, mã truy vấn và radar rủi ro" />

<sub>Minh họa 3D về ý tưởng hệ thống. Các ảnh giao diện và kết quả thực tế nằm ở phần bên dưới.</sub>

<p>
  <a href="#trai-nghiem">Trải nghiệm web</a> ·
  <a href="#radar">Radar</a> ·
  <a href="#kien-truc">Kiến trúc</a> ·
  <a href="#ket-qua">Kết quả</a> ·
  <a href="#chay-local">Chạy local</a> ·
  <a href="pipeline.md">Pipeline</a>
</p>

</div>

## Từ một câu hỏi đến một phép tính có thể kiểm tra

Dự án xây dựng trợ lý tiếng Việt trên báo cáo tài chính của **519 doanh nghiệp phi tài chính tại Việt Nam**. Người dùng có thể tra cứu, so sánh, xếp hạng, lọc nhiều điều kiện và hỏi tiếp theo ngữ cảnh. Mỗi kết quả số liệu đi kèm cách hiểu câu hỏi, mã Pandas, bảng/biểu đồ và nguồn.

Cùng snapshot đó, nhánh cảnh báo sử dụng lịch sử chỉ số và mẫu tuần tự để xếp hạng doanh nghiệp cần xem xét trong quý tiếp theo. Giao diện kết nối hỏi đáp, hồ sơ doanh nghiệp, xuất Excel và radar năm mức.

| Dữ liệu | Phạm vi |
| --- | --- |
| Doanh nghiệp | **519**, thuộc **17 ngành ICB cấp 2** |
| Quan sát | **9.489 doanh nghiệp–quý** |
| Thời gian | **2021Q1 → 2025Q4** |
| Nguồn | CafeF: BCTC quý/năm · VNDirect: danh mục và phân ngành |
| Phiên bản phục vụ web | `features_519_v2` · `risk_519_v3` |

<a id="trai-nghiem"></a>

## 🖥️ Trải nghiệm web

<a href="docs/assets/overview.png"><img src="docs/assets/overview.png" width="1100" alt="Trang tổng quan: quy mô dữ liệu, kỳ mới nhất, chỉ số cảnh báo và biểu đồ tài chính theo quý" /></a>

<p align="center"><sub>Tổng quan dữ liệu và tín hiệu tài chính theo quý. Nhấn ảnh để xem bản đầy đủ.</sub></p>

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>💬 Hỏi đáp tiếng Việt</h3>
      <a href="docs/assets/assistant.png"><img src="docs/assets/assistant.png" alt="Trợ lý xếp hạng năm doanh nghiệp ngành thép theo biên lợi nhuận năm 2024 và hiển thị biểu đồ" /></a>
      <p>Tra cứu, so sánh, xếp hạng và lọc điều kiện; xem cách hiểu, mã Pandas, biểu đồ và nguồn. Có thể xuất kết quả ra Excel.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Radar cảnh báo</h3>
      <a href="docs/assets/radar.png"><img src="docs/assets/radar.png" alt="Radar năm mức rủi ro theo ngành và danh sách doanh nghiệp cần xem xét" /></a>
      <p>Lọc ngành/mã/mức rủi ro, phóng to và mở hồ sơ. Tách rõ doanh nghiệp có điểm, đã suy giảm và chưa đủ dữ liệu.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🏢 Hồ sơ doanh nghiệp</h3>
      <a href="docs/assets/company.png"><img src="docs/assets/company.png" alt="Hồ sơ HPG với doanh thu, lợi nhuận, dòng tiền và thông tin cảnh báo" /></a>
      <p>Xem doanh thu, lợi nhuận, CFO, đòn bẩy và khả năng sinh lời theo quý; đối chiếu bảng năm cùng các yếu tố cảnh báo.</p>
    </td>
    <td width="50%" valign="top">
      <h3>📊 Đánh giá kết quả</h3>
      <a href="docs/assets/evaluation.png"><img src="docs/assets/evaluation.png" alt="Trang đánh giá hiển thị 80,4 phần trăm cho luật, 94,4 phần trăm cho Gemini và 840 trên 840 lượt hoàn tất" /></a>
      <p>Đối chiếu bộ luật với Gemini trên cùng đầu vào, xem kết quả theo cách diễn đạt và các chỉ số backtest rủi ro đã lưu.</p>
    </td>
  </tr>
</table>

<details>
<summary><b>Xem thêm: mẫu tuần tự và bảng cảnh báo</b></summary>

### Mẫu tuần tự

![Trang mẫu tuần tự: tín hiệu theo quý và các mẫu được khai phá](docs/assets/patterns.png)

### Bảng cảnh báo

![Trang cảnh báo: kỳ dự báo, số doanh nghiệp có điểm, ngưỡng cảnh báo và phân bố theo ngành](docs/assets/risk-overview.png)

</details>

Ảnh được chụp từ ứng dụng chạy cục bộ trên snapshot đã lưu. Câu hỏi minh họa dùng `rule_based` để không gọi API; web mặc định dùng Gemini. Đây không phải ảnh dựng giao diện.

### Thử một cuộc hội thoại

```text
Bạn: Doanh thu HPG năm 2024
Bạn: Còn lợi nhuận?
Bạn: So với năm trước tăng bao nhiêu?
Bạn: So sánh thêm HSG
```

Hoặc hỏi tiếp trên một bảng kết quả:

```text
Top 5 doanh nghiệp doanh thu cao nhất năm 2024
Trong số đó, công ty nào có lợi nhuận âm?
So sánh CFO của những công ty trên
```

Trợ lý kế thừa thông tin cần thiết, hiển thị câu đã bổ sung và hỏi lại khi tham chiếu mơ hồ. Xem [cơ chế hội thoại và phạm vi kết quả](docs/conversation.md).

<a id="radar"></a>

## 🎯 Radar tương tác

<p align="center">
  <img src="docs/assets/radar-zoom.gif" width="850" alt="Ghi lại thao tác phóng to radar: các mã doanh nghiệp hiện khi zoom rồi trở về toàn cảnh" />
</p>

<p align="center"><sub>Thao tác trên radar thật với cùng một snapshot; GIF minh họa zoom và hiện mã, không biểu diễn thời gian suy luận hay biến động thị trường.</sub></p>

- **Góc:** nhóm ngành; **khoảng cách:** mức rủi ro từ xanh dương đến đỏ.
- **Tương tác:** cuộn để zoom, kéo để di chuyển, tìm mã/tên và chọn điểm để mở hồ sơ.
- **Năm mức:** rất thấp, thấp, trung bình, cao, rất cao; cùng dùng ngưỡng đã chọn trên validation.
- **Trạng thái riêng:** doanh nghiệp đã suy giảm hoặc chưa có điểm không được tự gán vào vùng rủi ro thấp.
- **Hiệu ứng:** tia quét, điểm nhấn và sao băng ngoài vòng tròn; có hỗ trợ giảm chuyển động.

Ở kỳ **2026Q1**, hệ thống có **436 doanh nghiệp được chấm điểm**, **18 đã suy giảm** và **65 chưa có điểm**. Radar hiển thị điểm xếp hạng tương đối, chưa phải xác suất đã hiệu chỉnh hay bảo đảm an toàn đầu tư. [Quy tắc phân mức và ánh xạ bán kính →](docs/risk-radar.md)

<a id="kien-truc"></a>

## 🧩 Kiến trúc hệ thống

![Sơ đồ khối nổi: dữ liệu chuẩn hóa phục vụ hai nhánh NLP và cảnh báo, kết nối giao diện FastAPI](docs/assets/pipeline-3d.svg)

| Thành phần | Cách xử lý |
| --- | --- |
| **Dữ liệu** | Tải/phát lại nguồn, chuẩn hóa quý/năm, kiểm chất lượng, lưu phiên bản và checksum |
| **Hiểu câu hỏi** | Liên kết tên/mã/ngành/chỉ tiêu/kỳ, biểu diễn bằng QueryFrame và xử lý diễn đạt linh hoạt với Gemini |
| **Thực thi** | Kiểm tra AST, chạy Pandas trong worker cách ly, giới hạn thời gian và giữ đúng gửi–nhận khi có truy vấn đồng thời |
| **Hội thoại** | Lưu frame thành công và phạm vi bảng theo từng phiên, giới hạn lịch sử và TTL |
| **Cảnh báo** | Tạo cửa sổ thời gian, mã hóa tín hiệu, khai phá mẫu, so sánh mô hình và chấm điểm quý tới |
| **Giao diện** | FastAPI + JavaScript/SVG; dùng lại module của notebook, không chạy huấn luyện khi mở web |

Gemini được sử dụng qua API, không fine-tune trong dự án. Với câu hỏi số liệu, kết quả được tính trên snapshot; câu trả lời kiến thức tự do của mô hình được phân biệt với số liệu BCTC đã tra cứu.

<a id="ket-qua"></a>

## 📈 Kết quả thực nghiệm

### Hiểu câu hỏi tiếng Việt

| Phương pháp | Số lượt đúng | Tỷ lệ |
| --- | ---: | ---: |
| Bộ luật | 675/840 | **80,4%** |
| Gemini `llm_full` | 793/840 | **94,4%** |

![So sánh luật và Gemini trên bảy cách diễn đạt, tính từ các dự đoán đã lưu](reports/benchmark/gemini_llm_full/comparison.png)

Bộ đánh giá gồm **120 mục × 7 cách diễn đạt**, cùng snapshot và cách chấm theo kết quả thực thi. Đây là bộ **phát triển/hiệu chỉnh**, không phải phép đo held-out độc lập; các biến thể của một mục có tương quan. Kết quả truy vấn đơn lượt cũng không được coi là điểm hội thoại nhiều lượt trên web.

<details>
<summary><b>Đọc thêm theo độ khó</b></summary>

| Nhóm | Đầu vào | Bộ luật | Gemini |
| --- | ---: | ---: | ---: |
| Cơ bản | 630 | 621/630 — 98,6% | 600/630 — 95,2% |
| Tổ hợp | 210 | 54/210 — 25,7% | 193/210 — 91,9% |

Lợi thế tổng của Gemini chủ yếu nằm ở câu hỏi tổ hợp. Bộ luật vẫn có kết quả cao hơn trên nhóm cơ bản của bộ này.

</details>

[Thiết kế benchmark, lệnh chạy và kết quả từng kiểu →](docs/benchmark.md)

### Cảnh báo sớm rủi ro

| Phương pháp | PR-AUC test |
| --- | ---: |
| Luật lỗ quý gần nhất — P0 | 0,069 |
| Lịch sử bốn quý — B1 | 0,263 |
| Lịch sử + mẫu phổ biến — **B2 được chọn** | **0,279** |

Giao thức v3 dùng **1.216 cửa sổ test**, **33 nhãn dương**; B2 được chọn bằng validation. KTC 95% của B2 là **[0,157; 0,440]**. Chênh lệch B2–B1 **+0,016 [−0,020; +0,053]** chưa có ý nghĩa thống kê. Ngày khả dụng dùng proxy +45 ngày, nên kết quả thuộc backtest hồi cứu. [Định nghĩa nhãn, phép chia thời gian và so sánh đầy đủ →](docs/risk_v3.md)

<a id="chay-local"></a>

## 🚀 Chạy local

**Python 3.10–3.13**, chạy từ thư mục gốc. Nếu dùng môi trường Conda hiện có:

```powershell
git clone https://github.com/trungnd06/NLP_AI-Financial-Data-Assistant.git
cd NLP_AI-Financial-Data-Assistant
conda activate data_processing
python -m pip install -e ".[all]"
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Nếu chưa có môi trường, tạo bằng `conda create -n data_processing python=3.11 -y` trước khi activate. Điền `GEMINI_API_KEYS` vào `.env`; không đưa khóa lên Git.

### Chuẩn bị dữ liệu

`data/` không nằm trên GitHub. Máy mới cần **một** trong hai cách:

1. Khôi phục gói runtime bằng `scripts/render_data.py restore` sau khi cấu hình URL/checksum theo [hướng dẫn Render](docs/render-free.md).
2. Thu thập và xử lý theo notebook **00–03** hoặc các lệnh trong [pipeline](pipeline.md).

Khi dữ liệu đã sẵn sàng:

```powershell
python app/server.py
```

Mở **http://127.0.0.1:8000**. Dừng bằng **Ctrl+C trong terminal đang chạy server**. Cổng 8000 bận thì đóng server cũ hoặc chọn cổng khác:

```powershell
python -m uvicorn app.server:app --host 127.0.0.1 --port 8001
```

Muốn dùng offline bằng bộ luật, đặt `nlp.default_method: rule_based` trong `configs/app.yaml`. Không cần chạy lại toàn bộ notebook chỉ để mở web khi đã có artifact.

<details>
<summary><b>Kiểm tra và định dạng mã</b></summary>

```powershell
python -m ruff check src app scripts tests
python -m ruff format --check src app scripts tests
python -m pytest -q
```

Công cụ frontend chỉ phục vụ phát triển:

```powershell
npm ci
npm run format:check
npm test
```

Định dạng lại bằng `python -m ruff format src app scripts tests` hoặc `npm run format`. Chạy web không cần `npm install`.

</details>

## 📓 Lộ trình notebook

| Nhóm bước | Nội dung |
| --- | --- |
| **00–03** | Môi trường, thu thập, chuẩn hóa và đặc trưng tài chính |
| **04–05** | Benchmark, QueryFrame, Gemini và sinh truy vấn Pandas |
| **06–09** | Cửa sổ/nhãn, khai phá mẫu, chọn mô hình và đánh giá cuối |
| **10–11** | Service trợ lý và xuất bảng/hình kết quả |
| **12–13** | Hội thoại có ngữ cảnh và hỏi tiếp trên bảng kết quả |

Notebook gọi module trong `src/`; mã nghiệp vụ không phụ thuộc biến của kernel trước đó. [Xem đầy đủ 14 notebook và các lệnh tương ứng →](pipeline.md)

## 🗂️ Cấu trúc repo

```text
NLP_AI-Financial-Data-Assistant/
├── app/                       FastAPI và giao diện web
├── src/financial_assistant/    Dữ liệu, NLP, sandbox, hội thoại và mô hình
├── notebooks/                 Pipeline 00–13
├── configs/                   Cấu hình và danh mục doanh nghiệp
├── scripts/                   Lệnh pipeline, đánh giá và triển khai
├── evaluation/                Câu hỏi, gold và các tập nguồn
├── artifacts/                 Manifest, prompt, từ điển, encoder và mẫu
├── splits/                    Phép chia theo thời gian
├── reports/
│   ├── benchmark/             Kết quả hiện hành phục vụ web
│   └── benchmarks/            Thí nghiệm bổ sung đã lưu
├── report+slide/               Hai PDF nộp bài
├── docs/
│   └── assets/                Banner 3D, ảnh giao diện và GIF README
└── tests/                     Kiểm thử Python và UI
```

Dữ liệu cục bộ, khóa API, nguồn LaTeX và nguồn slide được Git bỏ qua. Hai PDF nộp bài và các ảnh dùng trong README là tài nguyên được công bố.

## 👥 Nhóm thực hiện

**Nhóm 05 · Học phần INT3406 4 · Giảng viên: TS. Trần Hồng Việt**

| Thành viên | Phần phụ trách |
| --- | --- |
| [Nguyễn Quang Trường](https://github.com/truong24022479) | Thu thập, chuẩn hóa và đặc trưng tài chính |
| [Lê Minh Đức](https://github.com/lmd-2510) | NLP, QueryFrame, sinh mã và đánh giá truy vấn |
| [Phạm Sỹ Toàn](https://github.com/toan3107) | Khai phá mẫu và đánh giá cảnh báo rủi ro |
| [Nguyễn Đức Trung](https://github.com/trungnd06) | Web, hội thoại, tích hợp và triển khai |

## 📚 Tài liệu

[Dữ liệu](docs/data_pipeline_00_02.md) · [Hội thoại](docs/conversation.md) · [Benchmark](docs/benchmark.md) · [Rủi ro v3](docs/risk_v3.md) · [Radar](docs/risk-radar.md) · [Render](docs/render-free.md)

Giao diện khai thác snapshot báo cáo tài chính, không phải bảng giá thời gian thực. Cảnh báo hỗ trợ ưu tiên kiểm tra số liệu, không thay thế thẩm định hay khuyến nghị đầu tư.

<p align="center">
  <img src="docs/assets/readme-footer.svg" width="100%" alt="" />
</p>
