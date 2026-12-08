#!/usr/bin/env python3
"""fa-report - build one self contained HTML report from a pack.

    python3 scripts/pack.py HPG --out /tmp/HPG.json
    python3 scripts/report.py /tmp/HPG.json --out /tmp/HPG.html

The output embeds its own SVG charts and CSS. No network, no JavaScript, no
third party package. Open it in a browser, or print it to PDF.
"""

import argparse
import datetime as dt
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chart as C  # noqa: E402


LABELS = {
    "moat": {"durable": "bền vững", "narrow": "hẹp", "none": "không có", "unknown": "chưa rõ"},
    "predictability": {"predictable": "dự đoán được", "mixed": "lẫn lộn", "unpredictable": "khó dự đoán"},
    "fcf": {"stable_positive": "dương và ổn định", "volatile": "biến động", "negative": "âm",
            "not_applicable_for_bank": "không áp dụng cho ngân hàng", "unknown": "chưa rõ"},
    "capex": {"asset_light": "nhẹ tài sản", "moderate": "trung bình", "asset_heavy": "thâm dụng vốn"},
    "dividends": {"regular_cash": "tiền mặt đều", "irregular_cash": "tiền mặt không đều",
                  "stock_only": "chỉ cổ phiếu", "none": "không trả cổ tức"},
    "balance_sheet": {"net_cash": "tiền mặt ròng", "conservative": "thận trọng", "moderate": "vừa",
                      "leveraged": "đòn bẩy cao", "bank": "ngân hàng", "unknown": "chưa rõ"},
    "dilution": {"stable_share_count": "số lượng ổn định", "share_count_grew": "số lượng tăng",
                 "unknown": "chưa rõ"},
    "red_flag": {"clean": "sạch", "watch": "cần theo dõi", "avoid": "nên tránh"},
    "rate": {"borrower": "đi vay ròng", "net_cash": "tiền mặt ròng", "bank": "ngân hàng"},
    "fx": {"unknown_without_export_share": "chưa đủ dữ liệu", "unknown": "chưa rõ"},
}


KEY_VI = {
    "roic_median_pct": "ROIC trung vị (%)",
    "capex_intensity_avg_pct": "CAPEX/doanh thu (%)",
    "net_debt_to_equity_x": "Nợ ròng/VCSH (x)",
    "interest_coverage_x": "Lãi vay/EBIT (x)",
    "share_change_pct": "Thay đổi số cổ phiếu (%)",
    "profit_cagr_5y_pct": "CAGR lợi nhuận 5 năm (%)",
    "hit_rate_pct": "Tỷ lệ đạt kế hoạch (%)",
    "years": "Số năm",
    "basis": "Cơ sở",
    "equity_to_asset_pct": "Vốn chủ/Tài sản (%)",
    "npl_pct": "Nợ xấu (%)",
    "spread_pct": "Chênh lệch (%)",
    "bond_10y_pct": "TPCP 10 năm (%)",
    "profit_minus_eps_growth_pp": "Chênh lệch tăng trưởng (điểm %)",
    "hit_rate_pat_pct": "Tỷ lệ đạt kế hoạch sau thuế (%)",
    "hit_rate_pbt_pct": "Tỷ lệ đạt kế hoạch trước thuế (%)",
    "eps_cagr_5y_pct": "CAGR EPS 5 năm (%)",
}

BASIS_VI = {"parent_profit": "LNST cổ đông mẹ", "profit_before_tax": "LN trước thuế",
            "ambiguous": "chưa rõ cơ sở"}


def fmt_value(value):
    """Render a test or flag value without ever leaking a Python repr."""
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            label = KEY_VI.get(key, key.replace("_", " "))
            if key == "basis" and item in BASIS_VI:
                parts.append("%s: %s" % (label, BASIS_VI[item]))
            elif isinstance(item, (int, float)) and abs(item) > 1e6:
                parts.append("%s: %s" % (label, C.fmt_vnd(item)))
            elif isinstance(item, (int, float)):
                decimals = 0 if float(item).is_integer() else 2
                parts.append("%s: %s" % (label, C.vi_number(item, decimals)))
            elif item is not None:
                parts.append("%s: %s" % (label, item))
        return "; ".join(parts)
    if isinstance(value, bool):
        return "có" if value else "không"
    if isinstance(value, (int, float)):
        if abs(value) > 1e6:
            return C.fmt_vnd(value)
        decimals = 0 if float(value).is_integer() else 2
        return C.vi_number(value, decimals)
    return "" if value is None else str(value)


def vi(group, key):
    if key is None:
        return "chưa rõ"
    return LABELS.get(group, {}).get(key) or str(key).replace("_", " ")


def esc(text):
    if text is None:
        return ""
    return html.escape(str(text), quote=False)


def money(value, digits=0):
    return C.fmt_vnd(value)


def pct(value, digits=1):
    return C.fmt_pct(value, digits)


def multiple(value, digits=2):
    return C.fmt_x(value, digits)


def day(value):
    return C.fmt_day(value)


def table(headers, rows, numeric=None, klass=""):
    numeric = set(numeric or [])
    head = "".join('<th class="%s">%s</th>' % ("num" if index in numeric else "", esc(name))
                   for index, name in enumerate(headers))
    body = []
    for row in rows:
        cells = "".join('<td class="%s">%s</td>' % ("num" if index in numeric else "", cell if cell is not None else "n/a")
                        for index, cell in enumerate(row))
        body.append("<tr>%s</tr>" % cells)
    return '<table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (
        klass, head, "".join(body))


def card(title, body, note=None, span=1):
    note_html = '<p class="note">%s</p>' % esc(note) if note else ""
    return ('<section class="card span%d"><h2>%s</h2>%s%s</section>'
            % (span, esc(title), body, note_html))


def kpi(label, value, note=None, tone=""):
    return ('<div class="kpi %s"><span class="kpi-label">%s</span><strong>%s</strong>%s</div>'
            % (tone, esc(label), esc(value),
               '<span class="kpi-note">%s</span>' % esc(note) if note else ""))


def legend(items):
    parts = ['<span class="legend-item"><i style="background:%s"></i>%s</span>' % (colour, esc(name))
             for name, colour in items]
    return '<div class="legend">%s</div>' % "".join(parts)


def fmt_tests(results):
    mapping = {True: ("Đạt", "ok"), False: ("Không đạt", "bad"), "unknown": ("Chưa rõ", "muted")}
    return mapping.get(results, ("Chưa rõ", "muted"))


def auto_verdict(pack):
    """A provisional label from the computed tests. The written analysis decides."""
    buffett = pack.get("derived", {}).get("buffett", {})
    signals = pack.get("derived", {}).get("signals", {})
    score = buffett.get("score", {})
    moat = buffett.get("moat", {}).get("label")
    capex = signals.get("capex", {}).get("label")
    predict = buffett.get("predictability", {}).get("label")
    one_dollar = buffett.get("one_dollar_test", {}).get("value_per_dollar_retained")
    spread = buffett.get("valuation", {}).get("spread_over_bond_pct")
    passed = score.get("passed") or 0
    computable = score.get("computable") or 0
    if computable == 0:
        return ("Thiếu dữ liệu", "muted", "không đủ kiểm tra để kết luận")
    if moat == "none" and capex == "asset_heavy":
        return ("Không đạt", "bad", "không có lợi thế cạnh tranh bền vững trong một ngành thâm dụng vốn")
    if predict == "unpredictable" and passed < 4:
        return ("Không đạt", "bad", "lợi nhuận khó dự đoán và phần lớn kiểm tra không đạt")
    if passed >= 6 and (one_dollar is None or one_dollar >= 1) and (spread is None or spread > 0):
        return ("Qua vòng lọc", "ok", "phần lớn kiểm tra đạt, giá không vượt xa giá trị không tăng trưởng")
    if passed >= 5 and spread is not None and spread <= 0:
        return ("Đúng doanh nghiệp, sai giá", "warn", "nền tảng kinh doanh tốt nhưng lợi suất trên giá thấp hơn trái phiếu")
    return ("Đạt một phần", "muted", "%d trên %d kiểm tra đạt" % (passed, computable))


def series(years, key):
    return [(str(row.get("year") or ""), row.get(key)) for row in years]


def build_html(pack):
    derived = pack.get("derived", {})
    years = derived.get("annual") or []
    summary = derived.get("summary") or {}
    signals = derived.get("signals") or {}
    buffett = derived.get("buffett") or {}
    price = pack.get("price") or {}
    fundamental = pack.get("fundamental") or {}
    peers = pack.get("peers") or {}
    macro = pack.get("macro") or {}
    company = pack.get("company") or {}
    profile = pack.get("profile") or {}

    name = company.get("name") or pack.get("symbol")
    ticker = pack.get("symbol")
    verdict, tone, reason = auto_verdict(pack)
    generated = (pack.get("generated_at") or "")[:16].replace("T", " ")
    last_year = years[-1] if years else {}

    head = """
<header>
  <div class="title">
    <p class="eyebrow">BÁO CÁO DOANH NGHIỆP · DỮ LIỆU FIREANT</p>
    <h1>%s <span class="ticker">%s</span></h1>
    <p class="sub">%s · ICB %s · Giá %s VND ngày %s · Vốn hoá %s</p>
  </div>
  <div class="verdict %s"><span>%s</span><small>%s</small></div>
</header>
<p class="fineprint">Lập lúc %s. Nhãn kết luận do máy tính từ các kiểm tra dữ liệu, không phải khuyến nghị đầu tư. Mọi số đều có thể tra lại theo mục Phụ lục.</p>
""" % (esc(name), esc(ticker), esc(company.get("exchange") or "n/a"), esc(company.get("icbCode") or ""),
       C.vi_number(price.get("close_vnd"), 0), day(price.get("as_of")),
       money(fundamental.get("marketCap")), tone, esc(verdict), esc(reason), esc(generated))

    score = buffett.get("score") or {}
    kpis = "".join([
        kpi("Giá đóng cửa", C.vi_number(price.get("close_vnd"), 0) + " VND",
            "1 năm %s" % pct(price.get("return_1y_pct")), "ok" if (price.get("return_1y_pct") or 0) >= 0 else "bad"),
        kpi("Vị thế 52 tuần", pct(price.get("position_in_52w_range_pct")),
            "thanh khoản trung vị %s/ngày" % money(price.get("median_turnover_20d_vnd"))),
        kpi("Kiểm tra Buffett", "%d/%d" % (score.get("passed") or 0, score.get("computable") or 0),
            "lợi thế cạnh tranh: %s" % vi("moat", (buffett.get("moat") or {}).get("label"))),
        kpi("Một đô la giữ lại", multiple((buffett.get("one_dollar_test") or {}).get("value_per_dollar_retained")),
            "cửa sổ %s" % "-".join(str(y) for y in (buffett.get("one_dollar_test") or {}).get("window", []))),
        kpi("Chênh lệch lợi suất", pct((buffett.get("valuation") or {}).get("spread_over_bond_pct")),
            "lợi suất trên vốn hoá so với TPCP 10 năm %s" % pct((buffett.get("valuation") or {}).get("bond_10y_pct"))),
        kpi("Cờ đỏ", str(buffett.get("red_flag_count") or 0),
            vi("red_flag", buffett.get("red_flag_label")),
            "bad" if (buffett.get("red_flag_count") or 0) >= 4 else ""),
    ])

    charts = []

    price_series = price.get("series") or []
    if price_series:
        charts.append(card("Giá và thanh khoản", "".join([
            '<div class="chart">%s</div>' % C.line_chart(
                [{"name": "Giá", "color": C.TEAL,
                  "points": [(day(row["date"]), (row.get("close_vnd") or 0) / 1000.0) for row in price_series]}],
                height=230, y_fmt=lambda v: C.vi_number(v, 0)),
            '<p class="axis-note">Giá đóng cửa, nghìn VND. %d phiên gần nhất.</p>' % len(price_series),
            '<div class="chart">%s</div>' % C.bar_chart(
                [day(row["date"])[:5] for row in price_series],
                [{"name": "Giá trị khớp", "color": C.BLUE,
                  "values": [(row.get("turnover_vnd") or 0) / 1e9 for row in price_series]}],
                height=150, y_fmt=lambda v: C.vi_number(v, 0), value_labels=False),
            '<p class="axis-note">Giá trị khớp, tỷ VND.</p>',
        ]), note="Nến và thanh khoản cùng thang thời gian. Khối lượng đột biến thường đi trước tin."))

    if years:
        charts.append(card("Doanh thu và lợi nhuận", "".join([
            '<div class="chart">%s</div>' % C.bar_chart(
                [str(row.get("year")) for row in years],
                [{"name": "Doanh thu", "color": C.BLUE,
                  "values": [(row.get("revenue") or 0) / 1e12 for row in years]},
                 {"name": "LNST cổ đông mẹ", "color": C.TEAL,
                  "values": [(row.get("parent_profit") or row.get("net_profit") or 0) / 1e12 for row in years]}],
                height=230, y_fmt=lambda v: C.vi_number(v, 0)),
            legend([("Doanh thu", C.BLUE), ("LNST cổ đông mẹ", C.TEAL)]),
            '<p class="axis-note">Nghìn tỷ VND. Doanh thu CAGR 3 năm %s, lợi nhuận %s.</p>'
            % (pct(summary.get("revenue_cagr_3y_pct")), pct(summary.get("profit_cagr_3y_pct"))),
            '<div class="chart">%s</div>' % C.line_chart(
                [{"name": "Biên gộp", "color": C.COPPER, "points": series(years, "gross_margin_pct")},
                 {"name": "ROE", "color": C.TEAL, "points": series(years, "roe_pct")}],
                height=190, y_fmt=lambda v: C.vi_number(v, 0)),
            legend([("Biên gộp", C.COPPER), ("ROE", C.TEAL)]),
            '<p class="axis-note">Phần trăm. Biên gộp đi ngang qua các năm là dấu hiệu của sức định giá.</p>',
        ])))

        charts.append(card("Dòng tiền", "".join([
            '<div class="chart">%s</div>' % C.bar_chart(
                [str(row.get("year")) for row in years],
                [{"name": "FCF", "color": C.COPPER, "values": [(row.get("fcf") or 0) / 1e12 for row in years]},
                 {"name": "Lợi nhuận của chủ sở hữu", "color": C.TEAL,
                  "values": [(row.get("owner_earnings") or 0) / 1e12 for row in years]}],
                height=220, y_fmt=lambda v: C.vi_number(v, 1 if abs(v) < 100 else 0)),
            legend([("FCF", C.COPPER), ("Lợi nhuận của chủ sở hữu", C.TEAL)]),
            '<p class="axis-note">Nghìn tỷ VND. Lợi nhuận của chủ sở hữu = CFO − CAPEX duy trì, với CAPEX duy trì là nhỏ hơn giữa CAPEX và khấu hao.</p>',
            '<div class="chart">%s</div>' % C.line_chart(
                [{"name": "CAPEX/Doanh thu", "color": C.RED, "points": series(years, "capex_intensity_pct")}],
                height=170, y_fmt=lambda v: C.vi_number(v, 0), zero=True),
            '<p class="axis-note">CAPEX trên doanh thu, phần trăm. Trên 10% là thâm dụng vốn.</p>',
        ]), note="Dòng tiền: %s. CAPEX: %s." % (vi("fcf", (signals.get("fcf") or {}).get("label")),
                                                vi("capex", (signals.get("capex") or {}).get("label")))))

    chart_rows = [row for row in peers.get("rows", []) if row.get("P/E") and row.get("ROE") is not None]
    company_pe = fundamental.get("pe")
    company_roe = last_year.get("roe_pct")
    if chart_rows and company_pe and company_roe is not None:
        points = [{"x": row["P/E"], "y": row["ROE"], "label": row.get("symbol"), "color": C.MUTED}
                  for row in chart_rows if 0 < row["P/E"] <= 45]
        excluded = sum(1 for row in chart_rows if not (0 < row["P/E"] <= 45))
        points.append({"x": company_pe, "y": company_roe, "label": ticker, "color": C.TEAL})
        charts.append(card("Bản đồ định giá ngành", "".join([
            '<div class="chart">%s</div>' % C.scatter_chart(
                points, x_label="P/E (lần)", y_label="ROE (%)", highlight=ticker,
                x_fmt=lambda v: C.vi_number(v, 0), y_fmt=lambda v: C.vi_number(v, 0)),
            '<p class="axis-note">P/E trục ngang, ROE trục dọc. Điểm xanh là công ty. Cùng nhóm ICB cấp 4, %d doanh nghiệp%s.</p>'
            % (peers.get("count") or 0, ", %d mã lỗ hoặc P/E trên 45 bị loại" % excluded if excluded else ""),
        ]), note="Góc trên trái là rẻ và sinh lời tốt. Chỉ so sánh trong cùng nhóm ngành."))

    if (pack.get("industry") or {}).get("history_tail"):
        history = pack["industry"]["history_tail"]
        charts.append(card("Chỉ số ngành", '<div class="chart">%s</div><p class="axis-note">Chỉ số ngành ICB %s, điểm, 30 phiên.</p>'
                           % (C.line_chart([{"name": "Ngành", "color": C.COPPER,
                                             "points": [(day(row.get("date")), row.get("close")) for row in history]}],
                                           height=190, y_fmt=lambda v: C.vi_number(v, 1)),
                              esc(pack["industry"].get("code")))))

    tests = buffett.get("tests") or []
    test_rows = []
    for item in tests:
        label, css = fmt_tests(item.get("passed"))
        value = fmt_value(item.get("value"))
        translated = item.get("vi") or {}
        test_rows.append([esc(translated.get("test") or item.get("test")),
                          '<span class="pill %s">%s</span>' % (css, label),
                          esc(value), esc(translated.get("threshold") or item.get("threshold"))])
    flags = buffett.get("red_flags") or []
    flag_rows = [[esc((flag.get("vi") or {}).get("flag") or flag.get("flag")),
                  esc(fmt_value(flag.get("value"))),
                  esc((flag.get("vi") or {}).get("threshold") or flag.get("threshold"))] for flag in flags]
    checks = card("Bộ lọc Buffett và Munger", "".join([
        table(["Kiểm tra", "Kết quả", "Giá trị", "Ngưỡng"], test_rows, numeric=(2,), klass="checks"),
        '<h3>Cờ đỏ khi đảo ngược</h3>',
        table(["Dấu hiệu", "Giá trị", "Ngưỡng"], flag_rows, klass="checks") if flag_rows
        else '<p class="empty">Không có cờ đỏ nào từ dữ liệu.</p>',
    ]), note="Điều kiện cần, không phải điểm số để xếp hạng. Đọc phần diễn giải trước khi kết luận.", span=2)

    valuation = buffett.get("valuation") or {}
    valuation_rows = [
        ["Lợi nhuận của chủ sở hữu bình quân 3 năm", money((buffett.get("owner_earnings") or {}).get("average_3y_vnd"))],
        ["Lợi suất trên vốn hoá", pct(valuation.get("owner_earnings_yield_pct"))],
        ["Lợi suất TPCP 10 năm", pct(valuation.get("bond_10y_pct"))],
        ["Chênh lệch", pct(valuation.get("spread_over_bond_pct"))],
        ["Giá trị không tăng trưởng ở lợi suất yêu cầu %s" % pct((valuation.get("required_return") or 0) * 100, 0),
         money(valuation.get("no_growth_value_vnd"))],
        ["Vốn hoá hiện tại", money(valuation.get("market_cap_vnd"))],
        ["Giá cao hơn giá trị không tăng trưởng", pct(valuation.get("price_above_no_growth_value_pct"))],
        ["ROE trung vị (proxy lợi suất dài hạn)", pct(valuation.get("munger_return_proxy_pct"))],
    ]
    charts.append(card("Định giá theo lợi nhuận của chủ sở hữu",
                       table(["Chỉ tiêu", "Giá trị"], valuation_rows, numeric=(1,)),
                       note="Giá trị không tăng trưởng = lợi nhuận của chủ sở hữu bình quân 3 năm chia lợi suất yêu cầu. Đây là biên dưới, không phải giá trị nội tại."))

    def macro_block(title, items):
        rows = []
        for item in items:
            latest = item.get("latest") or {}
            history = [h.get("value") for h in (item.get("history") or [])]
            if item.get("missing"):
                rows.append([esc(item.get("label")), "—", "không có chuỗi",
                             '<span class="pill muted">thiếu</span>', ""])
                continue
            value = latest.get("value")
            decimals = 0 if isinstance(value, (int, float)) and abs(value) >= 100 else 2
            item_name = (item.get("item") or "")
            rows.append([
                esc(item.get("label")),
                esc(item_name[:26] + ("…" if len(item_name) > 26 else "")),
                esc(latest.get("period") or ""),
                "%s %s" % (C.vi_number(value, decimals), esc(item.get("unit") or "")),
                C.sparkline(history),
            ])
        return card(title, table(["Kênh", "Chuỗi", "Kỳ", "Giá trị", "12 kỳ"], rows, numeric=(3,), klass="macro"),
                    note="Chuỗi do pack.py chọn theo ngành ICB cấp 2. Đọc tên chuỗi trước khi trích số.", span=2)

    if macro.get("vn"):
        charts.append(macro_block("Vĩ mô Việt Nam", macro["vn"]))
    if macro.get("global"):
        charts.append(macro_block("Vĩ mô thế giới", macro["global"]))

    holders = (pack.get("ownership") or {}).get("holders") or []
    holder_rows = [[esc(row.get("name")), pct((row.get("ownership") or 0) * 100),
                    "nước ngoài" if row.get("isForeigner") else ("tổ chức" if row.get("isOrganization") else "cá nhân"),
                    C.vi_number((row.get("shares") or 0) / 1e6, 1) + " triệu"]
                   for row in holders[:10]]
    dividend_rows = [[str(row.get("year")), C.vi_number(row.get("cash_dividend"), 0),
                      pct((row.get("stock_dividend") or 0) * 100 if (row.get("stock_dividend") or 0) <= 1
                          else row.get("stock_dividend")),
                      pct(row.get("payout_ratio_pct"))] for row in years]
    ownership = card("Sở hữu và cổ tức", "".join([
        '<h3>Cổ đông lớn</h3>',
        table(["Cổ đông", "Tỷ lệ", "Loại", "Cổ phiếu"], holder_rows, numeric=(1, 3), klass="holdings")
        if holder_rows else '<p class="empty">Không có dữ liệu cổ đông.</p>',
        '<h3>Cổ tức theo năm</h3>',
        table(["Năm", "Tiền mặt (VND/CP)", "Cổ phiếu (%)", "Tỷ lệ chi trả"], dividend_rows, numeric=(1, 2, 3))
        if dividend_rows else '<p class="empty">Không có dữ liệu cổ tức.</p>',
    ]), note="Cổ tức: %s. Số lượng cổ phiếu: %s." % (vi("dividends", (signals.get("dividends") or {}).get("label")),
                                              vi("dilution", (signals.get("dilution") or {}).get("label"))))

    events = (pack.get("events") or [])[:8]
    event_rows = [[day(row.get("date")), esc(row.get("label")), esc(row.get("title"))] for row in events]
    insider_rows = [[esc(row.get("name")), esc(row.get("position")),
                     C.vi_number((row.get("registeredVolume") or 0) / 1e3, 0) + " nghìn",
                     C.vi_number((row.get("executionVolume") or 0) / 1e3, 0) + " nghìn",
                     day(row.get("startDate"))]
                    for row in ((pack.get("ownership") or {}).get("insiders") or [])[:6]]
    activity = card("Sự kiện và giao dịch nội bộ", "".join([
        table(["Ngày", "Loại", "Nội dung"], event_rows) if event_rows else '<p class="empty">Không có sự kiện.</p>',
        '<h3>Giao dịch cổ đông lớn</h3>',
        table(["Người", "Chức vụ", "Đăng ký", "Thực hiện", "Bắt đầu"], insider_rows, numeric=(2, 3))
        if insider_rows else '<p class="empty">Không có giao dịch.</p>',
    ]), note="Mã chiều giao dịch chưa được tài liệu hoá, nên chỉ nêu khối lượng và ngày.")

    endpoints = pack.get("endpoints") or []
    families = sorted({re.sub(r"/[A-Z]{2,6}(?=/|$)", "/{symbol}", path) for path in endpoints})
    families = sorted({re.sub(r"/[A-Z0-9]{40,}", "/{uid}", path) for path in families})
    appendix = card("Phụ lục", "".join([
        '<p class="axis-note">%d lời gọi tới %d họ endpoint. Dữ liệu lấy lúc %s.</p>'
        % (len(endpoints), len(families), esc(generated)),
        "<ul class=\"endpoints\">%s</ul>" % "".join("<li><code>%s</code></li>" % esc(path) for path in families),
        '<h3>Quy ước số liệu</h3><ul class="endpoints">%s</ul>' % "".join(
            "<li><code>%s</code>: %s</li>" % (esc(key), esc(value))
            for key, value in (pack.get("conventions") or {}).items()),
    ]), note="Không có phụ lục này thì báo cáo không kiểm chứng được.", span=2)

    macro_and_checks = checks + ownership + activity + appendix

    body = "".join([
        head,
        '<div class="kpis">%s</div>' % kpis,
        '<div class="grid">%s</div>' % "".join(charts[:2]),
        '<div class="grid">%s</div>' % "".join(charts[2:4]),
        '<div class="grid">%s</div>' % "".join(charts[4:]),
        '<div class="grid">%s</div>' % macro_and_checks,
    ])

    return """<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s %s · Báo cáo doanh nghiệp</title>
<style>%s</style></head>
<body><main>%s</main>
<footer>Dữ liệu FireAnt, lấy ngày %s. Báo cáo phục vụ nghiên cứu, không phải khuyến nghị mua bán.</footer>
</body></html>""" % (esc(ticker), esc(name), CSS, body, esc(generated))


CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#16202a;--muted:#6b7a8c;--line:#e3e8ee;--teal:#0f766e;--red:#b91c1c;--amber:#b45309}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
main{max-width:1020px;margin:0 auto;padding:28px 20px 8px}
header{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;margin-bottom:6px}
.eyebrow{margin:0;font-size:10px;letter-spacing:.14em;color:var(--muted);text-transform:uppercase}
h1{margin:2px 0 4px;font-size:26px;letter-spacing:-.01em}
.ticker{color:var(--muted);font-weight:500}
.sub{margin:0;color:var(--muted);font-size:12.5px}
.verdict{border-radius:10px;padding:10px 14px;min-width:200px;text-align:right;background:#eef2f5}
.verdict span{display:block;font-weight:700;font-size:14px}
.verdict small{color:var(--muted);font-size:11px;line-height:1.35;display:block;margin-top:2px}
.verdict.ok{background:#e7f4f1;color:#0b5d55}
.verdict.bad{background:#fbeaea;color:#8f1d1d}
.verdict.warn{background:#fdf3e3;color:#8a5a06}
.verdict.muted{background:#eef2f5}
.fineprint{color:var(--muted);font-size:11px;margin:8px 0 18px}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin-bottom:14px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.kpi-label{display:block;font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:3px}
.kpi strong{font-size:15px;font-weight:650;letter-spacing:-.01em}
.kpi-note{display:block;font-size:10.5px;color:var(--muted);margin-top:2px}
.kpi.ok strong{color:var(--teal)} .kpi.bad strong{color:var(--red)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0}
.card.span2{grid-column:1 / -1}
.card h2{margin:0 0 10px;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:600}
.card h3{margin:14px 0 6px;font-size:12px;color:var(--ink)}
.note{margin:10px 0 0;font-size:11px;color:var(--muted)}
.chart{margin:2px 0 2px}
.axis-note{margin:0 0 12px;font-size:11px;color:var(--muted)}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:11px;color:var(--muted);margin:2px 0 8px}
.legend-item i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:-1px}
table{width:100%;border-collapse:collapse;font-size:12px;margin:2px 0}
th{text-align:left;font-weight:600;color:var(--muted);font-size:10px;text-transform:uppercase;letter-spacing:.06em;border-bottom:1px solid var(--line);padding:6px 8px 5px 0}
td{padding:6px 8px 6px 0;border-bottom:1px solid #f0f3f6;vertical-align:top;overflow-wrap:anywhere}
th.num,td.num{text-align:right;white-space:nowrap}
td.num,th.num{padding-right:14px}
.pill{display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:600;white-space:nowrap}
table.checks{table-layout:fixed}
table.checks th:first-child,table.checks td:first-child{width:38%}
table.checks th:nth-child(2),table.checks td:nth-child(2){width:13%}
table.checks th:nth-child(3),table.checks td:nth-child(3){width:25%}
table.checks th:last-child,table.checks td:last-child{width:24%}
table.checks td.num{white-space:normal}
table.macro td.num{white-space:normal}
table.macro svg{width:100%;max-width:110px;height:auto}
ul.endpoints code{word-break:break-all}
table.holdings{table-layout:fixed}
table.holdings th:nth-child(1),table.holdings td:nth-child(1){width:52%}
table.holdings th:nth-child(2),table.holdings td:nth-child(2){width:14%}
table.holdings th:nth-child(3),table.holdings td:nth-child(3){width:16%}
table.macro{table-layout:fixed}
table.macro th:nth-child(1),table.macro td:nth-child(1){width:22%}
table.macro th:nth-child(2),table.macro td:nth-child(2){width:26%}
table.macro th:nth-child(3),table.macro td:nth-child(3){width:14%}
table.macro th:nth-child(4),table.macro td:nth-child(4){width:24%}
table.macro th:nth-child(5),table.macro td:nth-child(5){width:14%}
.pill.ok{background:#e7f4f1;color:#0b5d55} .pill.bad{background:#fbeaea;color:#8f1d1d}
.pill.muted{background:#eef2f5;color:#5a6b7c} .pill.warn{background:#fdf3e3;color:#8a5a06}
.empty{color:var(--muted);font-size:12px}
ul.endpoints{margin:4px 0 0;padding-left:16px;font-size:11px;color:var(--muted)}
ul.endpoints code{font-size:10.5px;color:var(--ink)}
footer{max-width:1020px;margin:0 auto;padding:6px 20px 30px;color:var(--muted);font-size:11px}
@media (max-width:760px){header{flex-direction:column}.kpis{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}.verdict{text-align:left;width:100%}}
@media print{body{background:#fff}main{max-width:none;padding:0}.card{break-inside:avoid;border-color:#d8dee6}.kpis{grid-template-columns:repeat(3,1fr)}footer{display:none}}
"""


def main(argv):
    parser = argparse.ArgumentParser(prog="fa-report", description="Build a self contained HTML report from a pack")
    parser.add_argument("pack", help="JSON file written by pack.py")
    parser.add_argument("--out", help="output HTML path, default <SYMBOL>-report.html")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    with open(args.pack) as handle:
        pack = json.load(handle)
    if "error" in pack:
        print("pack contains an error, rebuild it: %s" % pack["error"], file=sys.stderr)
        return 1
    output = args.out or "%s-report.html" % (pack.get("symbol") or "company")
    html_text = build_html(pack)
    with open(output, "w") as handle:
        handle.write(html_text)
    if not args.quiet:
        print("%s: %s %s, %.0f KB" % (output, pack.get("symbol"),
                                      (pack.get("company") or {}).get("name", ""),
                                      len(html_text.encode()) / 1024.0), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
