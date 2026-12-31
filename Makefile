# Lối tắt cho pipeline. Trên Windows dùng Git Bash/MSYS make, hoặc chạy trực tiếp các lệnh python bên dưới.
PY ?= python -X utf8

.PHONY: install data replay features benchmark nlp-dev risk risk-legacy nlp-test stress stress-llm lexicon robustness analyze report all app test notebooks lint format frontend-check

install:
	$(PY) -m pip install -e ".[all]"

data:            ## bước 01–02 (cần mạng lần đầu)
	$(PY) scripts/build_reference.py --allow-network
	$(PY) scripts/collect_data.py --config configs/data_market.yaml --allow-network
	$(PY) scripts/normalize_data.py --config configs/normalization_market.yaml
	$(PY) scripts/collect_annual.py --allow-network
	$(PY) scripts/normalize_annual.py

replay:          ## kiểm tra lại snapshot offline (checksum, không gọi mạng) và chuẩn hóa lại
	$(PY) scripts/collect_data.py --config configs/data_market.yaml
	$(PY) scripts/normalize_data.py --config configs/normalization_market.yaml
	$(PY) scripts/collect_annual.py
	$(PY) scripts/normalize_annual.py

features:        ## bước 03
	$(PY) scripts/build_features.py

benchmark:       ## bước 04
	$(PY) scripts/build_benchmark.py

nlp-dev:         ## bước 05 (chỉ dev)
	$(PY) scripts/evaluate_nlp.py --split dev

risk:            ## pipeline cảnh báo đang phục vụ trên web
	$(PY) scripts/run_risk_pipeline.py --config configs/risk_v3.yaml

risk-legacy:     ## tái lập giao thức cũ khi cần
	$(PY) scripts/run_risk_pipeline.py
	$(PY) scripts/run_risk_sensitivity.py

nlp-test:        ## bước 09 NLP (test đóng băng, chạy một lần)
	$(PY) scripts/evaluate_nlp.py --split test --final

stress:          ## ba bộ câu hỏi viết tay (v2 đóng băng trước khi sửa parser, v3 kiểu chat đóng băng trước khi chạy)
	$(PY) scripts/build_stress_set.py --version nlp_stress_v1
	$(PY) scripts/build_stress_set.py --version nlp_stress_v2
	$(PY) scripts/build_stress_set.py --version nlp_stress_v3

LLM_METHODS = rule_based llm_schema llm_dict llm_full hybrid
stress-llm:      ## như trên nhưng chấm cả các phương pháp LLM (Gemini; có lưu đệm, chạy lại không tốn lượt)
	$(PY) scripts/build_stress_set.py --version nlp_stress_v1 --methods $(LLM_METHODS)
	$(PY) scripts/build_stress_set.py --version nlp_stress_v2 --methods $(LLM_METHODS)
	$(PY) scripts/build_stress_set.py --version nlp_stress_v3 --methods $(LLM_METHODS)

lexicon:         ## ablation từ điển (rule_based, không cần LLM)
	$(PY) scripts/run_lexicon_ablation.py

robustness:      ## nhiễu giữ nguyên nghĩa: bản đóng băng (v1) + bản rút mới (v2) cho luật; LLM trên mẫu 20 câu/split
	$(PY) scripts/run_robustness.py
	$(PY) scripts/run_robustness.py --salt v2
	$(PY) scripts/run_robustness.py --salt v2 --methods llm_full hybrid --sample 20 --perturbations original typo chat_style chat_style_typo

analyze:         ## McNemar ghép cặp + Holm, phân loại lỗi, chi phí/độ trễ (chỉ đọc kết quả đã lưu)
	$(PY) scripts/analyze_nlp.py

report:          ## bước 11: bảng và hình cục bộ
	$(PY) scripts/export_report.py
	$(PY) scripts/make_architecture_figure.py

all: features benchmark nlp-dev risk nlp-test stress lexicon robustness analyze report

app:
	$(PY) app/server.py

test:
	$(PY) -m pytest -q

notebooks:
	$(PY) scripts/check_notebooks.py

lint:
	$(PY) -m ruff check src app scripts tests
	$(PY) -m ruff format --check src app scripts tests

format:
	$(PY) -m ruff format src app scripts tests

frontend-check:
	npm run format:check
	npm test
