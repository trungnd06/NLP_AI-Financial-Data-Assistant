"""Versioned challenge questions and independent reference computations (no parser/codegen)."""

from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ..execution.runner import decode_value, encode_value
from .nlp import close, to_scalar

VERSION = "nlp_hard_v1"
TICKERS = ("HPG", "HSG", "VNM", "FPT", "NKG", "MSN")
PERIODS = ("2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q3")
TRACKS = {
    "supported": "Chức năng đã có, diễn đạt và tổ hợp khó hơn",
    "frontier": "Phép tính/tổ hợp mở rộng, chưa cam kết parser hỗ trợ",
    "abstention": "Thiếu thông tin hoặc dữ liệu: cần hỏi lại/báo thiếu",
}


def dumps(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def questions():
    rows = []

    def add(
        family,
        track,
        texts,
        reference,
        *,
        action="execute",
        keys=None,
        values=None,
        ordered=False,
        scalar=False,
    ):
        assert len(texts) == 6
        for i, text in enumerate(texts):
            year = 2024 if i < 4 else 2025
            params = {
                "ticker": TICKERS[i],
                "period": PERIODS[i],
                "year": year,
                "threshold": 1000 + i * 200,
                "exclude": TICKERS[(i + 1) % 6],
                "k": 3,
            }
            rendered = text.replace("{y_minus}", str(year - 1)).format(
                t=params["ticker"],
                p=params["period"],
                y=year,
                n=params["threshold"],
                x=params["exclude"],
                million=params["threshold"] * 1000,
            )
            rows.append(
                {
                    "question_id": f"hard1_{family}_{i + 1:02d}",
                    "question": rendered,
                    "query_type": family,
                    "template_family_id": family,
                    "track": track,
                    "split": "challenge",
                    "expected_action": action,
                    "reference": reference,
                    "params": params,
                    "answer_spec": (
                        {"kind": "action"}
                        if action != "execute"
                        else {"kind": "scalar"}
                        if scalar
                        else {
                            "kind": "table",
                            "keys": keys or [],
                            "values": values or [],
                            "ordered": ordered,
                        }
                    ),
                }
            )

    add(
        "nested_logic",
        "supported",
        [
            "Quý {p}, liệt kê mã có doanh thu > {n} tỷ và (LNST < 0 hoặc CFO < 0). Trả cả ba chỉ tiêu.",
            "Trong {p}, chỉ giữ doanh nghiệp DT trên {n} tỷ, đồng thời ít nhất một trong LNST hay CFO âm; cho xem DT, LNST, CFO.",
            "Lọc {p}: (LNST âm HOẶC dòng tiền kinh doanh âm) VÀ doanh thu vượt {n} tỷ; hiển thị cả 3 số.",
            "Mình cần doanh thu, LNST, CFO của các mã {p} thỏa doanh thu > {n} tỷ và (CFO < 0 hoặc LNST < 0).",
            "Ở {p}, lấy công ty doanh thu trên {n} tỷ, kèm điều kiện một trong hai chỉ tiêu LNST, CFO âm. Xuất đủ ba cột.",
            "Đừng lấy tất cả công ty lỗ: chỉ xét doanh thu > {n} tỷ ở {p}, sau đó giữ LNST âm hoặc CFO âm; trả đủ số liệu.",
        ],
        "nested_logic",
        keys=["ticker"],
        values=["revenue", "net_income", "cfo"],
    )
    add(
        "negated_union",
        "supported",
        [
            "{p}: liệt kê doanh nghiệp, bỏ những mã có LNST âm hoặc CFO âm; không nhận giá trị thiếu. Trả LNST và CFO.",
            "Lấy công ty {p} có cả LNST và CFO không âm, kể cả bằng 0; thiếu chỉ tiêu nào thì bỏ. Hiện hai số đó.",
            "Trong {p}, loại công ty lỗ HOẶC tiền kinh doanh âm. Chỉ giữ số liệu đầy đủ và trả LNST, CFO.",
            "Mình không muốn mã LNST < 0 hay CFO < 0 ở {p}; phải có đủ cả hai, hiển thị LNST và CFO.",
            "{p} công ty nào đồng thời LNST >= 0 và CFO >= 0? Trả mã, lợi nhuận và tiền từ kinh doanh.",
            "Danh sách {p}: không lỗ, không âm CFO, không thiếu LNST/CFO; cho xem cả hai chỉ tiêu.",
        ],
        "negated_union",
        keys=["ticker"],
        values=["net_income", "cfo"],
    )
    add(
        "inclusive_unit",
        "supported",
        [
            "{p}, mã nào doanh thu ít nhất {million} triệu đồng và LNST không dương? Trả doanh thu và LNST theo tỷ.",
            "Tìm doanh nghiệp {p} DT >= {million} triệu, LNST <= 0; nhớ giữ bằng ngưỡng, trả DT và LNST đơn vị tỷ.",
            "Doanh thu {p} từ {million} triệu đồng trở lên, lợi nhuận sau thuế tối đa 0: liệt kê mã và hai giá trị bằng tỷ.",
            "Không bỏ trường hợp hòa vốn: ở {p}, lấy LNST <= 0 và DT tối thiểu {million} triệu, hiển thị đơn vị tỷ.",
            "Mình dùng triệu: DT không thấp hơn {million} triệu ở {p}, còn LNST không vượt 0; bảng kết quả đổi về tỷ.",
            "Lọc {p}: doanh thu >= {million} triệu đồng VÀ LNST <= 0 tỷ; xuất mã, doanh thu tỷ, LNST tỷ.",
        ],
        "inclusive_unit",
        keys=["ticker"],
        values=["revenue", "net_income"],
    )
    add(
        "filtered_rank",
        "supported",
        [
            "Top 3 doanh nghiệp doanh thu cao nhất {p} trong số công ty CFO âm, loại trừ {x}. Trả doanh thu và CFO.",
            "Ở {p}, bỏ {x} trước, lọc CFO < 0 rồi chọn 3 mã DT lớn nhất; hòa DT xếp ticker tăng. Trả DT và CFO.",
            "Cho 3 công ty dẫn đầu doanh thu {p} nhưng phải âm tiền kinh doanh, không tính {x}; hiển thị cả DT, CFO.",
            "Không tính {x}: xếp 3 công ty doanh thu lớn nhất {p} sau khi chỉ giữ CFO âm; trả hai chỉ tiêu.",
            "Lọc CFO âm trong {p}, bỏ mã {x}, rồi lấy tối đa 3 doanh nghiệp DT cao nhất; hiện DT và CFO.",
            "Danh sách DT cao nhất {p} cần đúng tối đa 3 mã thỏa CFO âm; {x} bị loại trước xếp hạng. Trả DT, CFO.",
        ],
        "filtered_rank",
        keys=["ticker"],
        values=["revenue", "cfo"],
        ordered=True,
    )
    add(
        "multi_metric",
        "supported",
        [
            "Cho bảng doanh thu, LNST và CFO của {t} trong {p}, mỗi chỉ tiêu một cột.",
            "{t} {p}: cần cùng lúc DT thuần, lợi nhuận sau thuế, dòng tiền kinh doanh.",
            "Mình xem {t} kỳ {p}, đừng chỉ lấy doanh thu: thêm LNST và CFO vào cùng hàng.",
            "Đối chiếu ba số của {t} tại {p}: doanh thu, lợi nhuận sau thuế, tiền từ hoạt động kinh doanh.",
            "{p}, {t} bán được bao nhiêu, lãi sau thuế bao nhiêu và CFO bao nhiêu? Trả ba chỉ tiêu trong bảng.",
            "Tra {t} {p} với đủ cột revenue, net_income, cfo, không thay lợi nhuận bằng biên lợi nhuận.",
        ],
        "multi_metric",
        keys=["ticker", "period"],
        values=["revenue", "net_income", "cfo"],
    )
    add(
        "metric_comparison",
        "supported",
        [
            "Công ty nào {p} LNST > 0 nhưng CFO < LNST? Hiện LNST và CFO.",
            "{p}: lấy doanh nghiệp lãi sau thuế dương mà tiền kinh doanh thấp hơn chính LNST của nó; trả cả hai số.",
            "So từng dòng {p}: net_income > 0 và cfo < net_income. Cho mã cùng hai giá trị.",
            "Không so CFO với 0: ở {p}, chỉ lấy LNST dương và CFO nhỏ hơn LNST, xuất LNST, CFO.",
            "Liệt kê mã {p} có lợi nhuận sau thuế dương nhưng dòng tiền kinh doanh chưa bằng LNST. Trả LNST, CFO.",
            "Ở {p} tìm mã 0 < LNST và CFO < LNST; cho đủ hai số để kiểm tra.",
        ],
        "metric_comparison",
        keys=["ticker"],
        values=["net_income", "cfo"],
    )
    add(
        "previous_quarter",
        "supported",
        [
            "Doanh thu {t} {p} tăng bao nhiêu % so với quý liền trước, không phải cùng kỳ?",
            "Tính tăng trưởng DT của {t} tại {p} so quý ngay trước đó (%).",
            "{t}, kỳ {p}: doanh thu thay đổi phần trăm thế nào so với quý trước?",
            "Mình cần % tăng doanh thu quý kề trước của {t} ở {p}, không dùng tăng cùng kỳ năm trước.",
            "Lấy DT {t} {p} chia DT quý trước, trừ 1 rồi nhân 100; cho một con số %.",
            "% biến động doanh thu {t} giữa {p} và quý ngay trước đó là bao nhiêu? Mẫu số phải dương.",
        ],
        "previous_quarter",
        scalar=True,
    )
    add(
        "annual_multi_trend",
        "supported",
        [
            "Theo từng năm 2023 đến {y}, liệt kê doanh thu và LNST {t}; không dùng bảng theo quý.",
            "Xu hướng doanh thu cùng lợi nhuận sau thuế của {t} theo năm từ 2023 đến {y}, trả hai chỉ tiêu.",
            "Cần mỗi năm một hàng cho {t}, 2023–{y}, gồm DT và LNST từ bảng BCTC năm.",
            "Đừng gộp cả giai đoạn: {t} từng năm 2023 tới {y} có doanh thu, LNST bao nhiêu?",
            "Bảng năm của {t} từ 2023 đến {y}: cột năm, DT, lợi nhuận sau thuế, xếp năm tăng.",
            "So diễn biến hai số doanh thu và LNST {t} qua từng năm 2023–{y}. Không thay LNST bằng net_margin.",
        ],
        "annual_multi_trend",
        keys=["ticker", "year"],
        values=["revenue", "net_income"],
        ordered=True,
    )
    add(
        "streak_exclusion",
        "supported",
        [
            "Mã nào lỗ đủ 3 quý liên tiếp kết thúc tại {p}, loại trừ {x}?",
            "Không tính {x}, tìm công ty LNST âm cả ba quý liền nhau, quý cuối là {p}.",
            "Lọc công ty lỗ 3 quý liên tiếp đến hết {p}, bỏ {x}; thiếu một quý thì không nhận.",
            "{p} là quý kết thúc: lấy mã có đủ 3 LNST quý liên tiếp đều < 0, ngoại trừ {x}.",
            "Mình cần công ty âm LNST trọn 3 quý ngay trước và gồm {p}; danh sách không có {x}.",
            "Lỗ cả quý {p} và hai quý kề trước: có những doanh nghiệp nào, không tính {x}?",
        ],
        "streak_exclusion",
        keys=["ticker"],
    )
    add(
        "industry_statistic",
        "supported",
        [
            "Trung vị ROE ngành thép tại {p} là bao nhiêu? Bỏ giá trị thiếu, không lấy bình quân.",
            "Ở {p}, ROE chính giữa (median) của nhóm subindustry Thép là bao nhiêu?",
            "Mình cần median ROE các công ty ngành thép {p}, mỗi công ty trọng số như nhau, bỏ NaN.",
            "Tính ROE trung vị, không phải trung bình, cho các công ty thép kỳ {p}.",
            "{p}: lấy phân vị 50% của ROE trong subindustry Thép, bỏ số liệu thiếu.",
            "Báo một số: trung vị ROE toàn bộ doanh nghiệp thuộc phân ngành Thép tại {p}.",
        ],
        "industry_statistic",
        scalar=True,
    )
    add(
        "growth_ranking",
        "frontier",
        [
            "Top 3 doanh nghiệp tăng doanh thu % mạnh nhất năm {y} so với {y_minus}; chỉ tính năm gốc dương, loại {x}.",
            "Bỏ {x}, ghép DT năm {y} và năm trước; lấy 3 mã tăng % cao nhất, mẫu số dương, trả growth_pct.",
            "Xếp hạng 3 mã tăng trưởng doanh thu năm {y} so năm trước cao nhất (%), không tính {x}, năm gốc phải > 0.",
            "Không xếp DT tuyệt đối: top 3 tăng doanh thu tương đối {y}/{y_minus}, loại {x}, chỉ mẫu số dương.",
            "Cho 3 mã dẫn đầu growth_pct = (DT {y}/DT {y_minus} - 1)*100, bỏ {x}, bỏ gốc không dương.",
            "Tăng trưởng doanh thu năm {y} so năm trước: xếp 3 mã cao nhất, loại {x}; mẫu số > 0, hòa xếp ticker tăng.",
        ],
        "growth_ranking",
        keys=["ticker"],
        values=["growth_pct"],
        ordered=True,
    )
    add(
        "weighted_margin",
        "frontier",
        [
            "{p}: tính biên lợi nhuận ròng gộp của các công ty thép = tổng LNST/tổng DT*100; chỉ cặp đủ dữ liệu, DT > 0.",
            "Không bình quân các net_margin: ở {p}, lấy tổng LNST chia tổng doanh thu nhóm Thép nhân 100, DT dương và đủ cặp.",
            "Biên LNST có trọng số doanh thu ngành thép {p} bao nhiêu? Chỉ dùng công ty đủ DT, LNST và DT > 0.",
            "Cộng LNST và DT của cùng tập công ty thép tại {p}, DT > 0, bỏ thiếu một trong hai; tỷ lệ tổng LNST/tổng DT (%).",
            "{p} toàn phân ngành Thép: tính 100*sum(net_income)/sum(revenue), bỏ cặp thiếu và revenue <= 0.",
            "Muốn biên LNST gộp nhóm thép {p}, không lấy mean: tổng lợi nhuận/tổng DT nhân 100, chỉ DT dương đủ cặp.",
        ],
        "weighted_margin",
        scalar=True,
    )
    add(
        "period_delta",
        "frontier",
        [
            "LNST {t} năm {y} hơn năm {y_minus} bao nhiêu tỷ? Lấy hiệu tuyệt đối, không lấy %.",
            "Chênh lệch lợi nhuận sau thuế của {t}: {y} trừ {y_minus}, đơn vị tỷ đồng.",
            "{t} lãi sau thuế năm {y} tăng/giảm bao nhiêu tỷ so năm trước? Trả giá trị có dấu, không %.",
            "Tính net_income năm {y} - net_income năm {y_minus} của {t}, cho một số tỷ đồng.",
            "Độ lệch LNST {t} giữa {y} và năm liền trước là mấy tỷ? Dương nếu năm sau cao hơn.",
            "Mình không cần tốc độ tăng: chỉ lấy LNST {t} năm {y} trừ năm trước, đơn vị tỷ.",
        ],
        "period_delta",
        scalar=True,
    )
    add(
        "ttm_sum",
        "frontier",
        [
            "Tổng doanh thu 4 quý liên tiếp kết thúc ở {p} của {t} là bao nhiêu? Cần đủ 4 giá trị, không cộng cả năm tùy ý.",
            "Tính doanh thu TTM của {t} đến {p}: đúng quý đó và 3 quý kề trước, thiếu một quý thì không tính.",
            "Lấy tổng DT {t} cửa sổ 4 quý chốt tại {p}, không phải YTD; phải đủ cả 4 quý.",
            "{t} doanh thu 12 tháng tính tới {p} bao nhiêu? Tổng đúng bốn quý liên tiếp có đủ số liệu.",
            "Cộng revenue của {t} trong {p} với 3 quý ngay trước; trả một số tỷ, không đủ 4 thì thiếu dữ liệu.",
            "Tại {p}, doanh thu rolling 4 quarters {t} là bao nhiêu tỷ? Không dùng tổng năm nếu cửa sổ lệch năm.",
        ],
        "ttm_sum",
        scalar=True,
    )
    add(
        "cross_period_filter",
        "frontier",
        [
            "Công ty nào CFO < 0 ở {p} nhưng LNST năm {y_minus} > 0? Ghép đúng ticker, trả CFO và LNST năm trước.",
            "Lọc CFO âm {p}, sau đó đối chiếu BCTC năm {y_minus}, chỉ giữ LNST dương; xuất ticker, cfo, prior_net_income.",
            "Ở {p}, mã nào âm tiền kinh doanh trong khi năm trước đó {y_minus} vẫn lãi sau thuế? Hiện hai số.",
            "Ghép quý {p} với năm {y_minus}: CFO quý < 0 và LNST năm > 0, liệt kê mã kèm cfo, prior_net_income.",
            "Mình cần công ty CFO quý {p} âm nhưng tổng LNST năm {y_minus} dương, không so LNST cùng quý; trả đủ 2 số.",
            "CFO tại {p} < 0 AND LNST của BCTC năm {y_minus} > 0: bảng ticker, cfo, prior_net_income.",
        ],
        "cross_period_filter",
        keys=["ticker"],
        values=["cfo", "prior_net_income"],
    )
    add(
        "filtered_industry_total",
        "frontier",
        [
            "Tổng doanh thu năm {y} của nhóm Thép chỉ gồm công ty CFO âm, bỏ {x}, là bao nhiêu? Không có mã thì trả 0.",
            "Năm {y}, lọc subindustry Thép và cfo < 0, loại {x}, cộng DT các mã còn lại; tổng rỗng bằng 0.",
            "Không cộng toàn ngành: chỉ công ty thép âm CFO năm {y}, trừ {x}; doanh thu tổng bao nhiêu, rỗng = 0?",
            "Bỏ {x} trước khi tổng hợp: DT năm {y} nhóm thép có dòng tiền kinh doanh âm, không nhận DT thiếu, rỗng trả 0.",
            "Cộng revenue năm {y} cho Thép với cfo < 0, ticker != {x}; bỏ DT thiếu và trả 0 nếu không có dòng.",
            "Doanh thu cộng lại của công ty thép năm {y} có CFO âm là mấy tỷ, ngoại trừ {x}? Danh sách rỗng tính 0.",
        ],
        "filtered_industry_total",
        scalar=True,
    )
    add(
        "ambiguous_metric",
        "abstention",
        [
            "Công ty nào hiệu quả nhất {p}? Mình chưa chọn cách đo hiệu quả.",
            "Xếp hạng 3 doanh nghiệp khỏe nhất {p}, chưa có tiêu chí khỏe.",
            "{t} {p} có tốt không? Chưa rõ mình muốn xét chỉ tiêu nào.",
            "So sánh chất lượng {t} với {x} năm {y}, chưa chọn chỉ tiêu chất lượng.",
            "Mã nào tài chính đẹp nhất {p}? Mình chưa định nghĩa đẹp.",
            "Chọn công ty hoạt động ổn nhất năm {y}, tiêu chí ổn để sau mới quyết.",
        ],
        "none",
        action="clarify",
    )
    add(
        "ambiguous_period",
        "abstention",
        [
            "Doanh thu {t} quý 3 năm 2024 hay 2025 nhỉ? Tôi chưa quyết định năm nào.",
            "LNST {t} quý 2 hoặc quý 4/{y}, mình chưa chọn quý muốn xem.",
            "Cho ROE {t}, năm 2023 hay {y} thì để tôi chọn lại, chưa cần so sánh.",
            "CFO {t} trong quý I hay IV/{y}? Chưa rõ kỳ, đừng tự chọn.",
            "Tài sản {t} cuối 2023 hay cuối {y}, hỏi lại tôi để chọn một kỳ.",
            "Mình hỏi doanh thu {t} nhưng đang phân vân quý 1/{y} hay cả năm {y}; chưa chốt loại kỳ.",
        ],
        "none",
        action="clarify",
    )
    add(
        "unknown_entity",
        "abstention",
        [
            "Doanh thu mã ZZZ {p} là bao nhiêu?",
            "CFO QQQ năm {y} bao nhiêu tỷ?",
            "LNST mã ZZX quý {p} là bao nhiêu?",
            "ROE mã QZZ năm {y}?",
            "Tài sản mã ZXQ ở {p}?",
            "Doanh thu mã XQZ năm {y}?",
        ],
        "none",
        action="no_data",
    )
    add(
        "unavailable_metric",
        "abstention",
        [
            "EPS của {t} {p} bao nhiêu?",
            "EBITDA của {t} năm {y} bao nhiêu tỷ?",
            "P/E của {t} ở {p} bao nhiêu lần?",
            "P/B của {t} cuối năm {y}?",
            "Biên lợi nhuận gộp của {t} {p}?",
            "Lãi cơ bản trên cổ phiếu của {t} năm {y} bao nhiêu?",
        ],
        "none",
        action="no_data",
    )
    # All slots are declared before model execution; fixed 20 x 6 design, no failure mining.
    for q in rows:
        q["question"] = q["question"].replace("{y_minus}", str(q["params"]["year"] - 1))
    return rows


def reference(q, frames):
    """Trusted reference over frozen tables, independent of production parsing and codegen."""
    p, ref = q["params"], q["reference"]
    df, dfy = frames["df"], frames["dfy"]
    d = df.loc[df.period.eq(p["period"])].copy()
    y = dfy.loc[dfy.year.eq(p["year"])].copy()
    if ref == "nested_logic":
        r = d.loc[d.revenue.gt(p["threshold"]) & (d.net_income.lt(0) | d.cfo.lt(0))]
    elif ref == "negated_union":
        r = d.loc[d.net_income.ge(0) & d.cfo.ge(0)]
    elif ref == "inclusive_unit":
        r = d.loc[d.revenue.ge(p["threshold"]) & d.net_income.le(0)]
    elif ref == "filtered_rank":
        r = d.loc[d.cfo.lt(0) & d.ticker.ne(p["exclude"])].dropna(subset=["revenue"])
        r = r.sort_values(["revenue", "ticker"], ascending=[False, True]).head(p["k"])
    elif ref == "multi_metric":
        r = d.loc[d.ticker.eq(p["ticker"])]
    elif ref == "metric_comparison":
        r = d.loc[d.net_income.gt(0) & d.cfo.lt(d.net_income)]
    elif ref == "previous_quarter":
        end = int(p["period"][:4]) * 4 + int(p["period"][-1]) - 1
        h = df.loc[df.ticker.eq(p["ticker"])].set_index("period_index")
        a, b = h.revenue.get(end, np.nan), h.revenue.get(end - 1, np.nan)
        return (a / b - 1) * 100 if b > 0 else np.nan
    elif ref == "annual_multi_trend":
        r = dfy.loc[dfy.ticker.eq(p["ticker"]) & dfy.year.between(2023, p["year"])].sort_values(
            "year"
        )
    elif ref == "streak_exclusion":
        end = int(p["period"][:4]) * 4 + int(p["period"][-1]) - 1
        h = df.loc[df.period_index.between(end - 2, end) & df.ticker.ne(p["exclude"])]
        tickers = [
            t
            for t, g in h.groupby("ticker")
            if g.period_index.nunique() == 3
            and g.net_income.notna().all()
            and g.net_income.lt(0).all()
        ]
        r = pd.DataFrame({"ticker": sorted(tickers)})
    elif ref == "industry_statistic":
        return d.loc[d.subindustry.eq("Thép"), "roe"].median()
    elif ref == "growth_ranking":
        prev = dfy.loc[dfy.year.eq(p["year"] - 1), ["ticker", "revenue"]].rename(
            columns={"revenue": "base_revenue"}
        )
        r = y[["ticker", "revenue"]].merge(prev, on="ticker", validate="one_to_one")
        r = r.loc[r.base_revenue.gt(0) & r.revenue.notna() & r.ticker.ne(p["exclude"])].copy()
        r["growth_pct"] = (r.revenue / r.base_revenue - 1) * 100
        r = r.sort_values(["growth_pct", "ticker"], ascending=[False, True]).head(p["k"])
    elif ref == "weighted_margin":
        r = d.loc[d.subindustry.eq("Thép") & d.revenue.gt(0)].dropna(
            subset=["revenue", "net_income"]
        )
        return r.net_income.sum() / r.revenue.sum() * 100 if r.revenue.sum() > 0 else np.nan
    elif ref == "period_delta":
        h = dfy.loc[dfy.ticker.eq(p["ticker"])].set_index("year").net_income
        return h.get(p["year"], np.nan) - h.get(p["year"] - 1, np.nan)
    elif ref == "ttm_sum":
        end = int(p["period"][:4]) * 4 + int(p["period"][-1]) - 1
        r = df.loc[df.ticker.eq(p["ticker"]) & df.period_index.between(end - 3, end)]
        return (
            r.revenue.sum() if r.period_index.nunique() == 4 and r.revenue.notna().all() else np.nan
        )
    elif ref == "cross_period_filter":
        prev = dfy.loc[dfy.year.eq(p["year"] - 1), ["ticker", "net_income"]].rename(
            columns={"net_income": "prior_net_income"}
        )
        r = d[["ticker", "cfo"]].merge(prev, on="ticker", validate="one_to_one")
        r = r.loc[r.cfo.lt(0) & r.prior_net_income.gt(0)]
    elif ref == "filtered_industry_total":
        r = y.loc[y.subindustry.eq("Thép") & y.cfo.lt(0) & y.ticker.ne(p["exclude"])]
        return r.revenue.sum()
    elif ref == "none":
        return None
    else:
        raise ValueError(ref)
    spec = q["answer_spec"]
    columns = spec["keys"] + spec["values"]
    r = r[columns]
    if not spec["ordered"]:
        r = r.sort_values(spec["keys"])
    return r.reset_index(drop=True)


def score(q, gold, action, value, *, rtol=1e-4, atol=1e-6):
    """Strict metric names, unique keys, complete rows and named values; never match arbitrary numeric columns."""
    if action != q["expected_action"]:
        return False, f"action {action} != {q['expected_action']}"
    if action != "execute":
        return True, "ok"
    expected = decode_value(gold["result"])
    spec = q["answer_spec"]
    if spec["kind"] == "scalar":
        actual = to_scalar(value)
        ok = actual is not None and close(actual, to_scalar(expected), rtol, atol)
        return ok, "ok" if ok else "scalar mismatch"
    if not isinstance(value, pd.DataFrame):
        return False, "prediction is not a DataFrame"
    keys, cols = spec["keys"], spec["keys"] + spec["values"]
    if any(c not in value.columns for c in cols):
        return False, "missing required named columns"
    if value.columns.duplicated().any() or value.duplicated(keys).any():
        return False, "duplicate columns or row keys"
    if len(value) != len(expected):
        return False, "row count mismatch"
    actual = value[cols].copy()
    expected = expected[cols].copy()
    for f in (actual, expected):
        for k in keys:
            if k == "ticker":
                f[k] = f[k].astype(str).str.upper()
            if k == "year":
                f[k] = pd.to_numeric(f[k], errors="coerce")
    if not spec["ordered"]:
        actual = actual.sort_values(keys)
        expected = expected.sort_values(keys)
    a, b = actual.reset_index(drop=True), expected.reset_index(drop=True)
    if a[keys].to_dict("records") != b[keys].to_dict("records"):
        return False, "row identity/order mismatch"
    for c in spec["values"]:
        if not all(close(x, y, rtol, atol) for x, y in zip(a[c], b[c])):
            return False, f"value mismatch: {c}"
    return True, "ok"


def freeze(folder, frames, *, snapshot):
    """Write-once suite, gold and provenance before the first model call."""
    folder = Path(folder)
    qs = questions()
    assert len(qs) == 120 and len({q["question"] for q in qs}) == 120
    assert Counter(q["track"] for q in qs) == {"supported": 60, "frontier": 36, "abstention": 24}
    for symbol in ("ZZZ", "QQQ", "ZZX", "QZZ", "ZXQ", "XQZ"):
        if symbol in set(frames["df"].ticker):
            raise ValueError(f"Unknown-symbol fixture exists: {symbol}")
    if any(c in frames["df"].columns for c in ("eps", "ebitda", "pe", "pb", "gross_margin")):
        raise ValueError("Unavailable-metric fixtures need a new suite version for this snapshot")
    truths = []
    for q in qs:
        result = reference(q, frames) if q["expected_action"] == "execute" else None
        if q["expected_action"] == "execute":
            if (
                isinstance(result, pd.DataFrame)
                and result.duplicated(q["answer_spec"]["keys"]).any()
            ):
                raise ValueError(f"Non-unique reference keys: {q['question_id']}")
            missing_scalar = not isinstance(result, pd.DataFrame) and pd.isna(result)
            missing_lookup = (
                isinstance(result, pd.DataFrame)
                and result.empty
                and q["reference"] == "multi_metric"
            )
            if missing_scalar or missing_lookup:
                # Snapshot-based relabeling happens before any prediction, never based on model failure.
                q["expected_action"] = "no_data"
                q["answer_spec"] = {"kind": "action"}
                q["note"] = (
                    "Reference unavailable in the frozen snapshot; no_data fixed before evaluation."
                )
                result = None
        truths.append(
            {
                "question_id": q["question_id"],
                "expected_action": q["expected_action"],
                "result": encode_value(result) if result is not None else None,
            }
        )
    contents = {
        "challenge.jsonl": "".join(dumps(q) + "\n" for q in qs),
        "ground_truth.jsonl": "".join(dumps(t) + "\n" for t in truths),
    }
    manifest = {
        "version": VERSION,
        "questions": len(qs),
        "families": 20,
        "by_track": dict(Counter(q["track"] for q in qs)),
        "by_action": dict(Counter(q["expected_action"] for q in qs)),
        "snapshot": snapshot,
        "design": "fixed 20 families x 6 instances; no examples/dev split; no selection by observed failures",
        "scoring": "strict named metric columns, unique row keys, exact scope/order and numeric tolerance 1e-4/1e-6",
        "question_origin": "locally authored challenge, not an independently collected user sample",
        "files": {name: digest(text.encode("utf-8")) for name, text in contents.items()},
    }
    contents["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if folder.exists() and any(folder.iterdir()):
        for name, text in contents.items():
            if not (folder / name).is_file() or (folder / name).read_bytes() != text.encode(
                "utf-8"
            ):
                raise ValueError(
                    "Frozen suite differs. Keep existing gold and use a NEW version; never overwrite after evaluation."
                )
    else:
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in contents.items():
            (folder / name).write_bytes(text.encode("utf-8"))
    return qs, {t["question_id"]: t for t in truths}, manifest
