#!/usr/bin/env python3
"""fa-pack - every FireAnt series one company report needs, in one call.

    python3 scripts/pack.py HPG --out /tmp/hpg.json

The pack carries raw API blocks plus a `derived` section where the arithmetic is
already done: capex intensity, free cash flow stability, dilution, plan versus
actual profit, interest coverage, net debt. An agent reads the pack instead of
firing forty calls and inventing its own totals.

Data as of the last completed session. Nothing here forecasts.
"""

import argparse
import json
import os
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fa  # noqa: E402  (shares auth, caching and the HTTP envelope)

# --------------------------------------------------------------------------
# Which macro series matter for which ICB level 2 industry.
# Key is icbCode[:4]. Every indicator code is verified against
# /macro-economic/indicators for that source.
# --------------------------------------------------------------------------

MACRO_MAP = {
    "1010": {  # information technology
        "vn": [("nso", "iip", "Sản xuất công nghiệp"), ("customs", "export", "Xuất khẩu"),
               ("nso", "fdi", "FDI"), ("pmi", "pmi_spglobal", "PMI Việt Nam", "VN")],
        "global": [("nbs", "iip_nbs", "Sản xuất CN Trung Quốc"), ("pmi", "pmi_spglobal", "PMI S&P Global"),
                   ("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US")],
    },
    "1510": {  # telecom
        "vn": [("nso", "tongmuc", "Bán lẻ"), ("nso", "cpi", "CPI"), ("nso", "iip", "Sản xuất công nghiệp")],
        "global": [("pmi", "pmi_spglobal", "PMI S&P Global"), ("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US")],
    },
    "2010": {  # healthcare
        "vn": [("nso", "cpi", "CPI"), ("nso", "tongmuc", "Bán lẻ"), ("nso", "von_nsnn", "Vốn ngân sách")],
        "global": [("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US"), ("pmi", "pmi_spglobal", "PMI S&P Global")],
    },
    "3010": {  # banks
        "vn": [("sbv", "sbv_du_no_tin_dung", "Dư nợ tín dụng"), ("sbv", "sbv_lai_suat_lien_ngan_hang", "Lãi suất liên ngân hàng"),
               ("sbv", "sbv_ty_le_no_xau", "Nợ xấu hệ thống"), ("hnx", "gov_bond_benchmark_yield_hnx", "Lợi suất TPCP")],
        "global": [("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US"), ("bis", "credit_to_gdp_bis", "Tín dụng/GDP"),
                   ("pmi", "pmi_spglobal", "PMI S&P Global")],
    },
    "3020": {  # financial services
        "vn": [("sbv", "sbv_lai_suat_lien_ngan_hang", "Lãi suất liên ngân hàng"), ("hnx", "gov_bond_benchmark_yield_hnx", "Lợi suất TPCP"),
               ("vsdc", "vsdc_tkgd", "Tài khoản chứng khoán")],
        "global": [("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US"), ("pmi", "pmi_spglobal", "PMI S&P Global")],
    },
    "3030": {  # insurance
        "vn": [("hnx", "gov_bond_benchmark_yield_hnx", "Lợi suất TPCP"), ("nso", "cpi", "CPI"), ("nso", "tongmuc", "Bán lẻ")],
        "global": [("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US")],
    },
    "3510": {  # real estate
        "vn": [("sbv", "sbv_du_no_tin_dung", "Dư nợ tín dụng"), ("hnx", "gov_bond_benchmark_yield_hnx", "Lợi suất TPCP"),
               ("nso", "von_txh", "Vốn đầu tư toàn xã hội"), ("nso", "cpi", "CPI")],
        "global": [("nbs", "real_estate_nbs", "Bất động sản Trung Quốc"), ("bis", "property_price_bis", "Giá nhà (BIS)"),
                   ("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US")],
    },
    "4010": {  # autos
        "vn": [("nso", "tongmuc", "Bán lẻ"), ("customs", "import", "Nhập khẩu"), ("nso", "cpi", "CPI")],
        "global": [("nbs", "retail_nbs", "Bán lẻ Trung Quốc"), ("pmi", "pmi_spglobal", "PMI S&P Global")],
    },
    "4020": {  # personal and household goods
        "vn": [("nso", "tongmuc", "Bán lẻ"), ("customs", "export", "Xuất khẩu"), ("nso", "cpi", "CPI")],
        "global": [("nbs", "retail_nbs", "Bán lẻ Trung Quốc"), ("pmi", "pmi_spglobal", "PMI Mỹ", "US"),
                   ("nbs", "cpi_nbs", "CPI Trung Quốc")],
    },
    "4030": {  # media
        "vn": [("nso", "tongmuc", "Bán lẻ"), ("nso", "cpi", "CPI")],
        "global": [("pmi", "pmi_spglobal", "PMI S&P Global"), ("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US")],
    },
    "4040": {  # retail
        "vn": [("nso", "tongmuc", "Bán lẻ"), ("nso", "cpi", "CPI"), ("nso", "lao_dong", "Lao động")],
        "global": [("nbs", "retail_nbs", "Bán lẻ Trung Quốc"), ("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US")],
    },
    "4050": {  # travel and leisure
        "vn": [("nso", "khach_qt", "Khách quốc tế"), ("nso", "tongmuc", "Bán lẻ"), ("petrolimex", "plx_gia_ban_le", "Giá xăng dầu")],
        "global": [("pmi", "pmi_spglobal", "PMI Mỹ", "US"), ("nbs", "retail_nbs", "Bán lẻ Trung Quốc")],
    },
    "4510": {  # food and beverage
        "vn": [("nso", "cpi", "CPI"), ("customs", "export", "Xuất khẩu"), ("nso", "tongmuc", "Bán lẻ"),
               ("nso", "gia_nvl", "Giá nguyên liệu")],
        "global": [("nbs", "cpi_nbs", "CPI Trung Quốc"), ("pmi", "pmi_spglobal", "PMI Mỹ", "US")],
    },
    "4520": {  # convenience stores
        "vn": [("nso", "tongmuc", "Bán lẻ"), ("nso", "cpi", "CPI")],
        "global": [("nbs", "retail_nbs", "Bán lẻ Trung Quốc")],
    },
    "5010": {  # construction and materials
        "vn": [("nso", "von_txh", "Vốn đầu tư toàn xã hội"), ("nso", "iip", "Sản xuất công nghiệp"),
               ("sbv", "sbv_du_no_tin_dung", "Dư nợ tín dụng"), ("nso", "gia_nvl", "Giá nguyên liệu")],
        "global": [("nbs", "fai_nbs", "Đầu tư TSCĐ Trung Quốc"), ("nbs", "real_estate_nbs", "Bất động sản Trung Quốc"),
                   ("pmi", "pmi_spglobal", "PMI S&P Global")],
    },
    "5020": {  # industrial products and services
        "vn": [("nso", "iip", "Sản xuất công nghiệp"), ("nso", "von_txh", "Vốn đầu tư toàn xã hội"),
               ("customs", "export", "Xuất khẩu")],
        "global": [("pmi", "pmi_spglobal", "PMI Mỹ", "US"), ("nbs", "iip_nbs", "Sản xuất CN Trung Quốc")],
    },
    "5510": {  # basic resources, steel and mining
        "vn": [("nso", "iip", "Sản xuất công nghiệp"), ("nso", "gia_nvl", "Giá nguyên liệu"),
               ("customs", "export", "Xuất khẩu"), ("pmi", "pmi_spglobal", "PMI Việt Nam", "VN")],
        "global": [("nbs", "ppi_nbs", "PPI Trung Quốc"), ("nbs", "real_estate_nbs", "Bất động sản Trung Quốc"),
                   ("nbs", "pmi_nbs", "PMI chính thức Trung Quốc"), ("nbs", "fai_nbs", "Đầu tư TSCĐ Trung Quốc")],
    },
    "5520": {  # chemicals
        "vn": [("nso", "gia_nvl", "Giá nguyên liệu"), ("customs", "export", "Xuất khẩu"),
               ("nso", "iip", "Sản xuất công nghiệp"), ("pmi", "pmi_spglobal", "PMI Việt Nam", "VN")],
        "global": [("nbs", "ppi_nbs", "PPI Trung Quốc"), ("pmi", "pmi_spglobal", "PMI Mỹ", "US"),
                   ("nbs", "pmi_nbs", "PMI chính thức Trung Quốc")],
    },
    "6010": {  # energy
        "vn": [("petrolimex", "plx_gia_ban_le", "Giá bán lẻ xăng dầu"), ("nso", "iip", "Sản xuất công nghiệp"),
               ("customs", "export", "Xuất khẩu")],
        "global": [("nbs", "ppi_nbs", "PPI Trung Quốc"), ("pmi", "pmi_spglobal", "PMI Mỹ", "US")],
    },
    "6510": {  # infrastructure and utilities
        "vn": [("nso", "iip", "Sản xuất công nghiệp"), ("nso", "von_txh", "Vốn đầu tư toàn xã hội"),
               ("sbv", "sbv_du_no_tin_dung", "Dư nợ tín dụng")],
        "global": [("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US"), ("pmi", "pmi_spglobal", "PMI S&P Global")],
    },
}

# Where an indicator has many items or measures, name the one a report should use.
PREFERENCES = {
    ("nso", "cpi"): {"item": "chi_so_gia_tieu_dung", "role": "index_yoy"},
    ("nso", "iip"): {"item": "toan_nganh_cong_nghiep", "role": "index_yoy"},
    ("nso", "tongmuc"): {"item": "retail_total", "role": "index_yoy"},
    ("sbv", "sbv_lai_suat_lien_ngan_hang"): {"item": "qua_dem", "role": "rate"},
    ("hnx", "gov_bond_benchmark_yield_hnx"): {"item": "y10", "role": "yield_to_maturity"},
}

GENERIC_MACRO = {
    "vn": [("nso", "gdp", "GDP"), ("nso", "cpi", "CPI"), ("nso", "iip", "Sản xuất công nghiệp"),
           ("sbv", "sbv_du_no_tin_dung", "Dư nợ tín dụng")],
    "global": [("bis", "policy_rate_bis", "Lãi suất chính sách (Mỹ)", "US"), ("pmi", "pmi_spglobal", "PMI S&P Global"),
               ("nbs", "pmi_nbs", "PMI Trung Quốc")],
}

# Fields worth carrying into a report. Anything else is available with --full.
QUARTER_FIELDS = ("NetSale", "TotalRevenue", "GrossProfit", "ProfitAfterTax",
                  "ParentCompanyShareholderProfitAfterTax", "GrossMargin", "ROE", "TotalOperatingIncome")

CORE_FIELDS = [
    "TotalRevenue", "NetSale", "CostOfGoodSold", "GrossProfit", "OperatingProfit", "NetProfitFromOperatingActivity",
    "FinancialExpense", "InterestExpense", "SellingExpense", "ManagingExpense", "ProfitBeforeTax", "ProfitAfterTax",
    "ParentCompanyShareholderProfitAfterTax", "EBIT", "EBITDA", "TotalAsset", "TotalCurrentAsset", "Cash",
    "CashEquivalent", "ShortTermFinancialInvestment", "TotalInventory", "TotalDebt", "ShortTermInterestBearingDebt",
    "LongTermInterestBearingDebt", "StockHolderEquity", "TotalStockHolderEquity", "FixedAsset", "IntangibleAsset",
    "GoodWill", "InProgressLongTermAsset", "CAPEX", "DepreciationAndAmortization", "CashflowFromOperatingActivity",
    "CashflowFromInvestingActivity", "CashflowFromFinancingActivity", "FCF", "EffectOfForeignExchangeDifference",
    "ShareAtPeriodEnd", "BasicEPS", "ROE", "ROA", "GrossMargin", "OperatingMargin", "TotalDebtOverEquity",
    "InterestCoverageRatio", "CurrentRatio", "PiotroskiFScore", "AccrualScore", "CashDividend", "StockDividend",
    "PayoutRatio", "PlanningProfitAfterTax", "PlanningRevenue", "PlanningEPS", "SectorPE", "SectorPB", "SectorROE",
    "ROIC", "ROCE", "EVOverEBITDA", "SectorNetSale", "SectorProfitAfterTax", "SectorTotalAsset", "SectorROA",
    "TotalStockReturn", "CustomerLoan", "DepositOfCustomer", "TotalOperatingIncome", "NetInterestIncome", "NIM", "CIR", "NPLToLoan",
    "CAR", "LDR", "CreditRiskProvisionsExpense", "ProvisionForCustomerLoanLoss",
]


REFRESH = False  # set once from argv by main(); never mutated elsewhere
ENDPOINTS = []   # recorded so the report can print its own provenance


def get(path, params=None, max_age=0):
    """All network reads go through here so --refresh can bypass the disk cache."""
    if path not in ENDPOINTS:
        ENDPOINTS.append(path)
    return fa.api_get(path, params, max_age=0 if REFRESH else max_age)


def num(value):
    return value if isinstance(value, (int, float)) else None


def div(a, b):
    a, b = num(a), num(b)
    if a is None or not b:
        return None
    return a / b


def pct(a, b):
    r = div(a, b)
    return None if r is None else round(r * 100, 2)


def cagr(first, last, years):
    if not years or first is None or last is None or first <= 0 or last <= 0:
        return None
    return round(((last / first) ** (1.0 / years) - 1) * 100, 2)


def year_series(periods):
    """Annual rows oldest first, with the values map pulled out."""
    rows = []
    for row in periods or []:
        if row.get("quarter") not in (0, None):
            continue
        values = row.get("financialValues") or {}
        rows.append({"year": row.get("year"), "symbol": row.get("symbol"), "v": values})
    rows.sort(key=lambda r: r["year"] or 0)
    return rows


def fraction_pct(value):
    """financialValues stores ratios as fractions: 0.1257 means 12.57%."""
    value = num(value)
    return None if value is None else round(value * 100, 2)


def per_year(rows, is_bank=False):
    out = []
    for row in rows:
        v = row["v"]
        revenue = num(v.get("NetSale")) or num(v.get("TotalRevenue")) or num(v.get("TotalOperatingIncome"))
        capex = num(v.get("CAPEX"))
        cfo = num(v.get("CashflowFromOperatingActivity"))
        fcf = num(v.get("FCF"))
        if fcf is None and cfo is not None and capex is not None:
            fcf = cfo - capex
        debt = num(v.get("TotalDebt")) if not is_bank else None
        cash = (num(v.get("Cash")) or 0) + (num(v.get("CashEquivalent")) or 0) + (num(v.get("ShortTermFinancialInvestment")) or 0)
        interest_bearing = (num(v.get("ShortTermInterestBearingDebt")) or 0) + (num(v.get("LongTermInterestBearingDebt")) or 0)
        out.append({
            "year": row["year"],
            "revenue": revenue,
            "gross_profit": num(v.get("GrossProfit")),
            "operating_profit": num(v.get("OperatingProfit")) or num(v.get("NetProfitFromOperatingActivity")),
            "net_profit": num(v.get("ProfitAfterTax")),
            "parent_profit": num(v.get("ParentCompanyShareholderProfitAfterTax")),
            "ebit": num(v.get("EBIT")),
            "profit_before_tax": num(v.get("ProfitBeforeTax")),
            "ebitda": num(v.get("EBITDA")),
            "total_asset": num(v.get("TotalAsset")),
            "equity": num(v.get("TotalStockHolderEquity")) or num(v.get("StockHolderEquity")),
            "gross_debt": debt,
            "interest_bearing_debt": interest_bearing or None,
            "cash": cash or None,
            "net_debt": (debt - cash) if debt is not None else None,
            "equity_to_asset_pct": pct(num(v.get("TotalStockHolderEquity")) or num(v.get("StockHolderEquity")), num(v.get("TotalAsset"))),
            "customer_loan": num(v.get("CustomerLoan")),
            "customer_deposit": num(v.get("DepositOfCustomer")),
            "nim_pct": fraction_pct(v.get("NIM")),
            "cir_pct": fraction_pct(v.get("CIR")),
            "npl_pct": fraction_pct(v.get("NPLToLoan")),
            "car_pct": fraction_pct(v.get("CAR")),
            "ldr_pct": fraction_pct(v.get("LDR")),
            "capex": capex,
            "depreciation": num(v.get("DepreciationAndAmortization")),
            "maintenance_capex": (min(capex, num(v.get("DepreciationAndAmortization")))
                                  if capex is not None and num(v.get("DepreciationAndAmortization"))
                                  else capex),
            "cfo": cfo,
            "fcf": fcf,
            "owner_earnings": (cfo - min(capex, num(v.get("DepreciationAndAmortization"))))
            if cfo is not None and capex is not None and num(v.get("DepreciationAndAmortization"))
            else (cfo if cfo is not None else None),
            "market_cap_at_period_end": num(v.get("MarketCapAtPeriodEnd")),
            "roic_pct": fraction_pct(v.get("ROIC")),
            "sector_roic_pct": fraction_pct(v.get("SectorROIC")),
            "gross_margin_sector_pct": fraction_pct(v.get("SectorGrossMargin")),
            "sector_roe_pct": fraction_pct(v.get("SectorROE")),
            "fx_effect": num(v.get("EffectOfForeignExchangeDifference")),
            "shares": num(v.get("ShareAtPeriodEnd")),
            "eps": num(v.get("BasicEPS")),
            "interest_expense": num(v.get("InterestExpense")),
            "financial_expense": num(v.get("FinancialExpense")),
            "cash_dividend": num(v.get("CashDividend")),
            "stock_dividend": num(v.get("StockDividend")),
            "payout_ratio_pct": fraction_pct(v.get("PayoutRatio")),
            "plan_profit": num(v.get("PlanningProfitAfterTax")),
            "plan_revenue": num(v.get("PlanningRevenue")),
            "gross_margin_pct": pct(num(v.get("GrossProfit")), revenue),
            "fcf_margin_pct": pct(fcf, revenue),
            "owner_earnings_margin_pct": pct((cfo - min(capex, num(v.get("DepreciationAndAmortization"))))
                                             if cfo is not None and capex is not None
                                             and num(v.get("DepreciationAndAmortization")) else cfo, revenue),
            "capex_intensity_pct": pct(capex, revenue),
            "fixed_asset_ratio_pct": pct(num(v.get("FixedAsset")), num(v.get("TotalAsset"))),
            "interest_coverage_x": div(num(v.get("EBIT")) or num(v.get("NetProfitFromOperatingActivity")), num(v.get("InterestExpense"))),
            "net_debt_to_equity_x": div((debt - cash) if debt is not None else None, num(v.get("TotalStockHolderEquity")) or num(v.get("StockHolderEquity"))),
            "roe_pct": fraction_pct(v.get("ROE")),
            "roa_pct": fraction_pct(v.get("ROA")),
            "non_interest_financial_cost": (num(v.get("FinancialExpense")) - (num(v.get("InterestExpense")) or 0))
            if num(v.get("FinancialExpense")) is not None else None,
        })
    for index, row in enumerate(out):
        prev = out[index - 1] if index else None
        if row["equity"]:
            base = ((row["equity"] + prev["equity"]) / 2.0) if prev and prev["equity"] else row["equity"]
            row["roe_calc_pct"] = pct(row["parent_profit"] or row["net_profit"], base)
        if row["total_asset"]:
            base = ((row["total_asset"] + prev["total_asset"]) / 2.0) if prev and prev["total_asset"] else row["total_asset"]
            row["roa_calc_pct"] = pct(row["net_profit"], base)
    return out


def summarise(years):
    """The numbers a report argues from, computed once."""
    rows = [r for r in years if r["year"]]
    if not rows:
        return {"years": 0}
    fcf = [r["fcf"] for r in rows if r["fcf"] is not None]
    revenue = [r["revenue"] for r in rows if r["revenue"] is not None]
    shares = [r["shares"] for r in rows if r["shares"] is not None]
    margins = [r["gross_margin_pct"] for r in rows if r["gross_margin_pct"] is not None]
    plan_pairs = []
    for r in rows:
        plan = r["plan_profit"]
        pat = r["parent_profit"] or r["net_profit"]
        if not plan or not pat:
            continue
        plan_pairs.append({"year": r["year"], "plan_profit": plan, "actual_profit": pat,
                           "actual_pretax": r.get("profit_before_tax")})
    # The plan a company publishes is sometimes pre tax and sometimes after tax.
    # Pick the basis whose median plan/actual ratio sits closest to 1.0.
    def basis_ratio(key):
        ratios = [pair["plan_profit"] / pair[key] for pair in plan_pairs if pair.get(key)]
        return statistics.median(ratios) if ratios else None

    ratio_pat = basis_ratio("actual_profit")
    ratio_pbt = basis_ratio("actual_pretax")
    if ratio_pat is not None and abs(ratio_pat - 1) <= 0.05:
        plan_basis = "parent_profit"
    elif ratio_pbt is not None and abs(ratio_pbt - 1) <= 0.05:
        plan_basis = "profit_before_tax"
    else:
        # Neither basis matches the published plan closely. Say so instead of
        # scoring management against a number that may not be comparable.
        plan_basis = "ambiguous"
    def hit_rate(key):
        pairs = [pair for pair in plan_pairs if pair.get(key) and pair["plan_profit"]]
        if not pairs:
            return None
        return round(sum(1 for pair in pairs if pair[key] >= pair["plan_profit"]) / len(pairs) * 100, 1)
    chosen = "actual_profit" if plan_basis == "parent_profit" else "actual_pretax"
    plan_hits = [pair for pair in plan_pairs if pair.get(chosen) and pair["plan_profit"]]
    hits = [pair for pair in plan_hits if pair[chosen] >= pair["plan_profit"]]
    sign_changes = sum(1 for a, b in zip(fcf, fcf[1:]) if (a < 0) != (b < 0))
    summary = {
        "years": len(rows),
        "first_year": rows[0]["year"],
        "last_year": rows[-1]["year"],
        "revenue_cagr_3y_pct": cagr(revenue[-4], revenue[-1], 3) if len(revenue) >= 4 else None,
        "revenue_cagr_5y_pct": cagr(revenue[-6], revenue[-1], 5) if len(revenue) >= 6 else None,
        "profit_cagr_3y_pct": cagr(rows[-4]["parent_profit"] or rows[-4]["net_profit"],
                                  rows[-1]["parent_profit"] or rows[-1]["net_profit"], 3) if len(rows) >= 4 else None,
        "profit_cagr_5y_pct": cagr(rows[-6]["parent_profit"] or rows[-6]["net_profit"],
                                  rows[-1]["parent_profit"] or rows[-1]["net_profit"], 5) if len(rows) >= 6 else None,
        "fcf_years_positive": sum(1 for value in fcf if value > 0),
        "fcf_years_total": len(fcf),
        "fcf_mean": round(statistics.mean(fcf), 0) if fcf else None,
        "fcf_min": min(fcf) if fcf else None,
        "fcf_max": max(fcf) if fcf else None,
        "fcf_coefficient_of_variation": round(statistics.pstdev(fcf) / abs(statistics.mean(fcf)), 2)
        if len(fcf) > 1 and statistics.mean(fcf) else None,
        "fcf_sign_changes": sign_changes,
        "gross_margin_stdev_pct": round(statistics.pstdev(margins), 2) if len(margins) > 1 else None,
        "share_count_change_pct": round((shares[-1] / shares[0] - 1) * 100, 2) if len(shares) > 1 and shares[0] else None,
        "plan_vs_actual": [{
            "year": pair["year"],
            "plan_profit": pair["plan_profit"],
            "actual_pat": pair["actual_profit"],
            "actual_pbt": pair.get("actual_pretax"),
            "delta_pat_pct": round((pair["actual_profit"] / pair["plan_profit"] - 1) * 100, 2)
            if pair.get("actual_profit") else None,
            "delta_pbt_pct": round((pair["actual_pretax"] / pair["plan_profit"] - 1) * 100, 2)
            if pair.get("actual_pretax") else None,
        } for pair in plan_pairs],
        "plan_basis": plan_basis,
        "plan_basis_ratio_pat": round(ratio_pat, 3) if ratio_pat else None,
        "plan_basis_ratio_pbt": round(ratio_pbt, 3) if ratio_pbt else None,
        "plan_years": len(plan_pairs),
        "plan_hit_rate_pct": round(len(hits) / len(plan_hits) * 100, 1) if plan_hits else None,
        "plan_hit_rate_pat_pct": hit_rate("actual_profit"),
        "plan_hit_rate_pbt_pct": hit_rate("actual_pretax"),
        "eps_cagr_3y_pct": cagr(rows[-4]["eps"], rows[-1]["eps"], 3) if len(rows) >= 4 and rows[-4].get("eps") else None,
        "eps_cagr_5y_pct": cagr(rows[-6]["eps"], rows[-1]["eps"], 5) if len(rows) >= 6 and rows[-6].get("eps") else None,
        "capex_intensity_avg_pct": round(statistics.mean([r["capex_intensity_pct"] for r in rows
                                                          if r["capex_intensity_pct"] is not None]), 2)
        if any(r["capex_intensity_pct"] is not None for r in rows) else None,
        "capex_to_depreciation_last": div(rows[-1]["capex"], rows[-1]["depreciation"]),
        "cash_conversion_5y": div(sum(r["cfo"] or 0 for r in rows), sum((r["parent_profit"] or r["net_profit"] or 0) for r in rows)),
        "fx_effect_sum": sum(r["fx_effect"] for r in rows if r["fx_effect"] is not None) or None,
        "non_interest_financial_cost_sum": sum(r["non_interest_financial_cost"] for r in rows
                                               if r["non_interest_financial_cost"] is not None) or None,
        "last": rows[-1],
    }
    return summary


def signals(years, summary, company_type):
    """Rule based labels so two reports on two companies reach verdicts the same way.

    Every label carries the numbers that produced it. The report still explains;
    it just does not decide the threshold over again each time.
    """
    is_bank = str(company_type).lower() == "bank"
    last = years[-1] if years else {}
    out = {}

    positive = summary.get("fcf_years_positive") or 0
    total = summary.get("fcf_years_total") or 0
    cv = summary.get("fcf_coefficient_of_variation")
    if not total:
        fcf_label = "unknown"
    elif is_bank:
        fcf_label = "not_applicable_for_bank"
    elif positive >= max(total - 1, 3) and (cv is None or cv < 1.0):
        fcf_label = "stable_positive"
    elif positive * 2 >= total:
        fcf_label = "volatile"
    else:
        fcf_label = "negative"
    out["fcf"] = {"label": fcf_label, "years_positive": positive, "years_total": total,
                  "coefficient_of_variation": cv, "sign_changes": summary.get("fcf_sign_changes")}

    intensity = summary.get("capex_intensity_avg_pct")
    if intensity is None:
        capex_label = "unknown"
    elif intensity <= 5:
        capex_label = "asset_light"
    elif intensity <= 10:
        capex_label = "moderate"
    else:
        capex_label = "asset_heavy"
    out["capex"] = {"label": capex_label, "avg_intensity_pct": intensity,
                    "capex_to_depreciation_last": round(summary["capex_to_depreciation_last"], 2)
                    if summary.get("capex_to_depreciation_last") is not None else None,
                    "fixed_asset_ratio_pct": last.get("fixed_asset_ratio_pct")}

    cash_years = [r["year"] for r in years[-5:] if (r.get("cash_dividend") or 0) > 0]
    stock_years = [r["year"] for r in years[-5:] if (r.get("stock_dividend") or 0) > 0]
    if not cash_years and not stock_years:
        dividend_label = "none"
    elif len(cash_years) >= 4:
        dividend_label = "regular_cash"
    elif cash_years:
        dividend_label = "irregular_cash"
    else:
        dividend_label = "stock_only"
    out["dividends"] = {"label": dividend_label, "cash_years_last5": cash_years,
                        "stock_years_last5": stock_years,
                        "last_cash_dividend_vnd": last.get("cash_dividend"),
                        "payout_ratio_pct": last.get("payout_ratio_pct")}

    if is_bank:
        out["balance_sheet"] = {"label": "bank", "equity_to_asset_pct": last.get("equity_to_asset_pct"),
                                "nim_pct": last.get("nim_pct"), "cir_pct": last.get("cir_pct"),
                                "npl_pct": last.get("npl_pct"), "car_pct": last.get("car_pct"),
                                "ldr_pct": last.get("ldr_pct")}
    else:
        net_debt = last.get("net_debt")
        nde = last.get("net_debt_to_equity_x")
        if net_debt is not None and net_debt < 0:
            label = "net_cash"
        elif nde is None:
            label = "unknown"
        elif nde < 1:
            label = "conservative"
        elif nde < 2:
            label = "moderate"
        else:
            label = "leveraged"
        short_debt = None
        values = last.get("values") or {}
        short_term = values.get("ShortTermInterestBearingDebt")
        interest_bearing = (short_term or 0) + (values.get("LongTermInterestBearingDebt") or 0)
        if interest_bearing:
            short_debt = round((short_term or 0) / interest_bearing * 100, 1)
        out["balance_sheet"] = {"label": label, "net_debt_vnd": net_debt,
                                "net_debt_to_equity_x": nde,
                                "interest_coverage_x": last.get("interest_coverage_x"),
                                "short_term_debt_share_pct": short_debt}

    share_change = summary.get("share_count_change_pct")
    profit_cagr = summary.get("profit_cagr_5y_pct")
    bonus_factor = 1.0
    bonus_years = []
    for row in years:
        dividend = row.get("stock_dividend") or 0
        if dividend > 1:
            dividend = dividend / 100.0
        if dividend > 0:
            bonus_years.append(row["year"])
        bonus_factor *= (1 + dividend)
    bonus_growth = round((bonus_factor - 1) * 100, 1)
    beyond_bonus = round(share_change - bonus_growth, 1) if share_change is not None else None
    if share_change is None:
        dilution_label = "unknown"
    elif abs(share_change) <= 2:
        dilution_label = "stable_share_count"
    else:
        dilution_label = "share_count_grew"
    out["dilution"] = {"label": dilution_label, "share_change_pct": share_change,
                       "bonus_implied_growth_pct": bonus_growth,
                       "growth_beyond_bonus_pp": beyond_bonus,
                       "stock_dividend_years": bonus_years,
                       "profit_cagr_5y_pct": profit_cagr,
                       "eps_cagr_5y_pct": summary.get("eps_cagr_5y_pct"),
                       "note": "a fact, not a verdict. Bonus shares move the share count without moving value, and dividend timing does not line up perfectly with period end share counts. Growth beyond the bonus estimate may be a cash issue or an employee scheme; whether it was dilutive depends on the issue price, which this source does not carry."}

    plan_years = summary.get("plan_years") or 0
    hit = summary.get("plan_hit_rate_pct")
    if plan_years < 3:
        promise_label = "insufficient_years"
    elif summary.get("plan_basis") == "ambiguous":
        promise_label = "basis_ambiguous"
    elif hit is not None and hit >= 60:
        promise_label = "plans_roughly_met"
    else:
        promise_label = "plans_missed"
    out["promises"] = {"label": promise_label, "years": plan_years, "hit_rate_pct": hit,
                       "detail": summary.get("plan_vs_actual")}

    if not is_bank:
        parent_profit = last.get("parent_profit") or last.get("net_profit")
        short_term_debt = (last.get("values") or {}).get("ShortTermInterestBearingDebt")
        shock = None
        profit_hit = None
        if short_term_debt and parent_profit:
            shock = short_term_debt * 0.01
            profit_hit = round(shock / parent_profit * 100, 1)
            shock = round(shock)
        interest_burden = None
        if last.get("interest_expense") and parent_profit:
            interest_burden = round(last["interest_expense"] / parent_profit * 100, 1)
        out["rate_sensitivity"] = {
            "label": "borrower" if (last.get("net_debt") or 0) > 0 else "net_cash",
            "method": "one point rise applied to all short term interest bearing debt, other things equal",
            "one_point_cost_vnd": shock,
            "one_point_cost_pct_of_profit": profit_hit,
            "interest_expense_pct_of_profit": interest_burden,
            "short_term_debt_share_pct": out["balance_sheet"]["short_term_debt_share_pct"],
        }
    else:
        out["rate_sensitivity"] = {"label": "bank",
                                   "nim_pct": last.get("nim_pct"),
                                   "ldr_pct": last.get("ldr_pct"),
                                   "note": "deposits reprice before loans in a tightening cycle"}

    fx_sum = summary.get("non_interest_financial_cost_sum")
    profit_sum = sum((r["parent_profit"] or r["net_profit"] or 0) for r in years)
    out["fx_sensitivity"] = {
        "label": "unknown_without_export_share",
        "fx_effect_sum_vnd": summary.get("fx_effect_sum"),
        "non_interest_financial_cost_sum_vnd": fx_sum,
        "non_interest_financial_cost_pct_of_profit": round(fx_sum / profit_sum * 100, 1)
        if fx_sum and profit_sum else None,
        "note": "no USD/VND series in the catalog; export and import shares are external",
    }
    return out


TEST_VI = {
    "owner earnings positive on average": ("Lợi nhuận của chủ sở hữu bình quân dương", "> 0 đồng"),
    "one dollar retained created one dollar of value": ("Mỗi đồng giữ lại tạo ra ít nhất một đồng giá trị", ">= 1,0x"),
    "moat: returns and pricing power hold up": ("Lợi thế cạnh tranh: lợi suất và sức định giá bền", ">= 2 trên 4 điểm"),
    "earnings are predictable enough to reason about ten years out": ("Lợi nhuận đủ dự đoán để nhìn 10 năm", ">= 3 trên 4 điểm"),
    "balance sheet survives a bad year": ("Bảng cân đối chịu được một năm xấu", "nợ ròng/VCSH < 2x và lãi vay/EBIT >= 3x"),
    "management met the profit plan it published": ("Ban lãnh đạo đạt kế hoạch lợi nhuận đã công bố", ">= 50% số năm, trên đúng cơ sở kế hoạch"),
    "owner earnings yield beats the ten year government bond": ("Lợi suất trên vốn hoá cao hơn TPCP 10 năm", "> 0 điểm"),
}

FLAG_VI = {
    "free cash flow was negative in three or more years": ("Dòng tiền tự do âm từ ba năm trở lên", "từ 3 năm âm"),
    "interest cover below 3x": ("Khả năng trả lãi dưới 3 lần", "< 3 lần"),
    "net debt above twice equity": ("Nợ ròng trên hai lần vốn chủ", "> 2 lần"),
    "capital intensive business earning below 10 percent on capital": (
        "Thâm dụng vốn nhưng lợi suất trên vốn dưới 10%", "ROIC < 10% và CAPEX > 10% doanh thu"),
    "gross margin fell three years in a row": ("Biên gộp giảm ba năm liên tiếp", "xu hướng giảm"),
    "profit plan missed in most years": ("Trượt kế hoạch lợi nhuận phần lớn số năm", "< 50% số năm"),
    "revenue swings too much for a ten year forecast": ("Doanh thu dao động quá mạnh để dự báo 10 năm", "hệ số biến thiên > 0,35"),
    "free cash flow changed sign three or more times": ("Dòng tiền tự do đổi dấu từ ba lần trở lên", ">= 3 lần"),
}


def buffett(years, summary, market_cap_vnd, bond_pct, required_return, company_type):
    """Tests drawn from the public Buffett and Munger criteria, each with its threshold.

    These are necessary conditions, not a score to rank by. A company that fails
    one can still be a good investment for a reason the data cannot see, and a
    company that passes all of them can still be a bad one at the wrong price.
    """
    is_bank = str(company_type).lower() == "bank"
    rows = [row for row in years if row.get("year")]
    out = {"tests": [], "owner_earnings": {}, "one_dollar_test": {}, "moat": {},
           "predictability": {}, "red_flags": [], "valuation": {}}
    if not rows:
        return out

    def add(name, passed, value, threshold, note=None):
        out["tests"].append({"test": name, "passed": passed, "value": value, "threshold": threshold,
                             **({"note": note} if note else {})})

    oe = [row["owner_earnings"] for row in rows if row.get("owner_earnings") is not None]
    oe_recent = oe[-3:]
    oe_avg = statistics.mean(oe_recent) if oe_recent else None
    oe_yield = (oe_avg / market_cap_vnd * 100) if oe_avg is not None and market_cap_vnd else None
    out["owner_earnings"] = {
        "definition": "operating cash flow minus maintenance capex, where maintenance capex is the smaller of capex and depreciation",
        "why": "Buffett's owner earnings, in cash form. No working capital sign convention is applied because the field does not state its sign.",
        "per_year": [{"year": row["year"], "owner_earnings": row.get("owner_earnings"),
                      "margin_pct": row.get("owner_earnings_margin_pct"),
                      "capex": row.get("capex"), "depreciation": row.get("depreciation"),
                      "maintenance_capex": row.get("maintenance_capex")} for row in rows],
        "average_3y_vnd": round(oe_avg) if oe_avg is not None else None,
        "yield_pct": round(oe_yield, 2) if oe_yield is not None else None,
    }
    add("owner earnings positive on average", None if oe_avg is None else oe_avg > 0,
        round(oe_avg) if oe_avg is not None else None, "> 0 VND")

    retained = 0.0
    paid = 0.0
    usable = []
    for row in rows:
        profit = row.get("parent_profit") or row.get("net_profit")
        if profit is None:
            continue
        cash_out = (row.get("cash_dividend") or 0) * (row.get("shares") or 0)
        retained += profit
        paid += cash_out
        usable.append(row)
    retained -= paid
    first_cap = usable[0].get("market_cap_at_period_end") if usable else None
    last_cap = usable[-1].get("market_cap_at_period_end") if usable else None
    if retained > 0 and first_cap and last_cap:
        created = last_cap - first_cap
        out["one_dollar_test"] = {
            "window": [usable[0]["year"], usable[-1]["year"]],
            "retained_vnd": round(retained),
            "cash_paid_out_vnd": round(paid),
            "market_value_change_vnd": round(created),
            "value_per_dollar_retained": round(created / retained, 2),
            "label": "passes" if created >= retained else "fails",
        }
        add("one dollar retained created one dollar of value", created >= retained,
            round(created / retained, 2), ">= 1.0x")
    else:
        out["one_dollar_test"] = {"label": "not_applicable", "retained_vnd": round(retained),
                                  "reason": "retained earnings are zero or negative, or market cap history is missing"}
        add("one dollar retained created one dollar of value", "unknown", None, ">= 1.0x")

    roic = [row["roic_pct"] for row in rows if row.get("roic_pct") is not None]
    roe = [row["roe_pct"] for row in rows if row.get("roe_pct") is not None]
    margins = [(row["gross_margin_pct"], row.get("gross_margin_sector_pct")) for row in rows
               if row.get("gross_margin_pct") is not None]
    above_sector = sum(1 for own, sector in margins if sector is not None and own > sector)
    roic_median = round(statistics.median(roic), 2) if roic else None
    roe_median = round(statistics.median(roe), 2) if roe else None
    margin_stdev = summary.get("gross_margin_stdev_pct")
    moat_points = 0
    moat_notes = []
    if roic_median is not None and roic_median >= 15:
        moat_points += 1
        moat_notes.append("ROIC at or above 15 percent")
    if roe_median is not None and roe_median >= 15:
        moat_points += 1
        moat_notes.append("ROE at or above 15 percent")
    if margins and above_sector >= max(2, len(margins) // 2 + 1):
        moat_points += 1
        moat_notes.append("gross margin above the ICB sector in most years")
    if margin_stdev is not None and margin_stdev <= 3:
        moat_points += 1
        moat_notes.append("gross margin stable within 3 points")
    out["moat"] = {
        "score": moat_points,
        "label": "durable" if moat_points >= 3 else ("narrow" if moat_points == 2 else "none"),
        "roic_median_pct": roic_median,
        "roic_above_15_years": sum(1 for value in roic if value >= 15),
        "roe_median_pct": roe_median,
        "gross_margin_above_sector_years": above_sector,
        "gross_margin_stdev_pct": margin_stdev,
        "evidence": moat_notes,
        "caveat": "price competition shows up in margins before it shows up in returns; a high ROIC in one cycle year is not a moat",
    }
    add("moat: returns and pricing power hold up", moat_points >= 2, moat_points, "score >= 2 of 4")

    revenue = [row["revenue"] for row in rows if row.get("revenue")]
    profits = [(row.get("parent_profit") or row.get("net_profit")) for row in rows
               if (row.get("parent_profit") or row.get("net_profit"))]
    def cv(series):
        if len(series) < 3:
            return None
        mean = statistics.mean(series)
        return round(statistics.pstdev(series) / abs(mean), 2) if mean else None
    revenue_cv, profit_cv = cv(revenue), cv(profits)
    sign_changes = summary.get("fcf_sign_changes")
    predictable_points = sum([
        revenue_cv is not None and revenue_cv <= 0.25,
        profit_cv is not None and profit_cv <= 0.4,
        margin_stdev is not None and margin_stdev <= 3,
        sign_changes is not None and sign_changes <= 1,
    ])
    out["predictability"] = {
        "score": predictable_points,
        "label": "predictable" if predictable_points >= 3 else ("mixed" if predictable_points == 2 else "unpredictable"),
        "revenue_cv": revenue_cv, "profit_cv": profit_cv,
        "gross_margin_stdev_pct": margin_stdev, "fcf_sign_changes": sign_changes,
        "caveat": "six years is short. A commodity producer can look stable through one cycle.",
    }
    add("earnings are predictable enough to reason about ten years out", predictable_points >= 3,
        predictable_points, "score >= 3 of 4")

    balance = signals(rows, summary, company_type)["balance_sheet"]
    if is_bank:
        leverage_ok = (balance.get("npl_pct") is None or balance.get("npl_pct") < 3) and \
                      (balance.get("equity_to_asset_pct") or 0) >= 6
        add("balance sheet survives a bad year", leverage_ok,
            {"equity_to_asset_pct": balance.get("equity_to_asset_pct"), "npl_pct": balance.get("npl_pct")},
            "equity/assets >= 6% and NPL < 3%")
    else:
        nde = balance.get("net_debt_to_equity_x")
        coverage = balance.get("interest_coverage_x")
        leverage_ok = (nde is None or nde < 2) and (coverage is None or coverage >= 3)
        add("balance sheet survives a bad year", leverage_ok,
            {"net_debt_to_equity_x": nde, "interest_coverage_x": coverage},
            "net debt/equity < 2x and interest cover >= 3x")
    out["leverage_test"] = {"passed": leverage_ok, "detail": balance}

    plan_years = summary.get("plan_years") or 0
    hit = summary.get("plan_hit_rate_pct")
    plan_basis = summary.get("plan_basis")
    if plan_years < 3 or plan_basis == "ambiguous":
        add("management met the profit plan it published", "unknown",
            {"years": plan_years, "basis": plan_basis,
             "hit_rate_pat_pct": summary.get("plan_hit_rate_pat_pct"),
             "hit_rate_pbt_pct": summary.get("plan_hit_rate_pbt_pct")},
            "hit rate >= 50% over 3 years, on a basis that matches the published plan")
    else:
        add("management met the profit plan it published", (hit or 0) >= 50,
            {"hit_rate_pct": hit, "years": plan_years, "basis": plan_basis},
            "hit rate >= 50% over 3 years")

    bond = bond_pct
    spread = round(oe_yield - bond, 2) if (oe_yield is not None and bond is not None) else None
    no_growth_value = (oe_avg / required_return) if (oe_avg is not None and required_return) else None
    gap = round((market_cap_vnd / no_growth_value - 1) * 100, 1) if no_growth_value and market_cap_vnd else None
    out["valuation"] = {
        "owner_earnings_yield_pct": round(oe_yield, 2) if oe_yield is not None else None,
        "bond_10y_pct": bond,
        "spread_over_bond_pct": spread,
        "required_return": required_return,
        "no_growth_value_vnd": round(no_growth_value) if no_growth_value else None,
        "market_cap_vnd": market_cap_vnd,
        "price_above_no_growth_value_pct": gap,
        "munger_return_proxy_pct": roe_median,
        "method": "no growth perpetuity on the three year average owner earnings at the required return. A bound, not intrinsic value.",
    }
    add("owner earnings yield beats the ten year government bond", None if spread is None else spread > 0,
        {"spread_pct": spread, "bond_10y_pct": bond}, "> 0 points over the bond")

    flags = []
    def flag(name, value, threshold, note=None):
        flags.append({"flag": name, "value": value, "threshold": threshold, **({"note": note} if note else {})})
    if (summary.get("fcf_years_total") or 0) and (summary.get("fcf_years_positive") or 0) <= (summary["fcf_years_total"] - 3):
        flag("free cash flow was negative in three or more years",
             "%s of %s" % (summary.get("fcf_years_total", 0) - summary.get("fcf_years_positive", 0),
                           summary.get("fcf_years_total")), "3 or more negative years")
    if not is_bank and balance.get("interest_coverage_x") is not None and balance["interest_coverage_x"] < 3:
        flag("interest cover below 3x", round(balance["interest_coverage_x"], 2), "< 3x")
    if not is_bank and (balance.get("net_debt_to_equity_x") or 0) > 2:
        flag("net debt above twice equity", balance.get("net_debt_to_equity_x"), "> 2x")
    if roic_median is not None and roic_median < 10 and (summary.get("capex_intensity_avg_pct") or 0) > 10:
        flag("capital intensive business earning below 10 percent on capital",
             {"roic_median_pct": roic_median, "capex_intensity_avg_pct": summary.get("capex_intensity_avg_pct")},
             "ROIC < 10% with capex > 10% of revenue")
    if margins and len(margins) >= 4:
        margins_only = [own for own, _ in margins]
        if margins_only[-1] < margins_only[0] and margins_only[-1] < margins_only[-2] < margins_only[-3]:
            flag("gross margin fell three years in a row", round(margins_only[-1], 2), "falling trend")
    if plan_years >= 3 and plan_basis != "ambiguous" and (hit or 0) < 50:
        flag("profit plan missed in most years", "%.1f%% hit rate" % hit, "< 50%")
    if revenue_cv is not None and revenue_cv > 0.35:
        flag("revenue swings too much for a ten year forecast", revenue_cv, "CV > 0.35")
    if (summary.get("fcf_sign_changes") or 0) >= 3:
        flag("free cash flow changed sign three or more times", summary.get("fcf_sign_changes"), ">= 3 changes")
    out["red_flags"] = flags
    out["red_flag_count"] = len(flags)
    out["red_flag_label"] = "clean" if len(flags) <= 1 else ("watch" if len(flags) <= 3 else "avoid")

    for item in out["tests"]:
        translation = TEST_VI.get(item["test"])
        if translation:
            item["vi"] = {"test": translation[0], "threshold": translation[1]}
    for item in out["red_flags"]:
        translation = FLAG_VI.get(item["flag"])
        if translation:
            item["vi"] = {"flag": translation[0], "threshold": translation[1]}

    computable = [item for item in out["tests"] if item["passed"] is not None]
    out["score"] = {
        "passed": sum(1 for item in computable if item["passed"] is True),
        "computable": len(computable),
        "total_tests": len(out["tests"]),
    }
    return out


def price_block(symbol):
    end = fa.now_local().date()
    start = end - fa.dt.timedelta(days=400)
    rows = get("/symbols/%s/historical-quotes" % symbol,
                      {"startDate": start.isoformat(), "endDate": end.isoformat(), "limit": 400}, max_age=600)
    rows = rows or []
    if not rows:
        return {"missing": "no quotes"}
    closes = [r for r in rows if r.get("priceClose") is not None]
    traded = [r for r in closes if (r.get("totalVolume") or 0) > 0]
    if traded:
        closes = traded
    unit = closes[0].get("unit") or 1
    recent = closes[:20]
    turnover = [r.get("totalValue") for r in recent if r.get("totalValue") is not None]
    foreign = [(r.get("buyForeignValue") or 0) - (r.get("sellForeignValue") or 0) for r in recent]
    last = closes[0]
    close_vnd = last["priceClose"] * unit
    highs = [r["priceHigh"] for r in closes if r.get("priceHigh")]
    lows = [r["priceLow"] for r in closes if r.get("priceLow")]
    high52 = max(highs) * unit if highs else None
    low52 = min(lows) * unit if lows else None
    def ret(days):
        if len(closes) <= days:
            return None
        base = closes[days]["priceClose"]
        return round((last["priceClose"] / base - 1) * 100, 2) if base else None
    return {
        "as_of": (last.get("date") or "")[:10],
        "close_vnd": round(close_vnd, 0),
        "unit_multiplier": unit,
        "change_pct_1d": round((last["priceClose"] / last["priceBasic"] - 1) * 100, 2) if last.get("priceBasic") else None,
        "return_1m_pct": ret(20),
        "return_3m_pct": ret(60),
        "return_1y_pct": ret(250),
        "high_52w_vnd": round(high52, 0) if high52 else None,
        "low_52w_vnd": round(low52, 0) if low52 else None,
        "position_in_52w_range_pct": round((close_vnd - low52) / (high52 - low52) * 100, 1) if high52 and low52 and high52 > low52 else None,
        "median_turnover_20d_vnd": round(statistics.median(turnover), 0) if turnover else None,
        "foreign_net_20d_vnd": round(sum(foreign), 0),
        "sessions": len(closes),
        "series": [{"date": (row.get("date") or "")[:10],
                    "close_vnd": round((row.get("priceClose") or 0) * (row.get("unit") or 1)),
                    "turnover_vnd": row.get("totalValue")}
                   for row in reversed(closes[:260])],
    }


def resolve_macro(source, indicator, area=None, points=12):
    """Pick the most usable series for a source and indicator, then its last points."""
    try:
        listing = get("/macro-economic/series",
                             {"source": source, "indicator": indicator, "limit": 60}, max_age=6 * 3600)
    except fa.ApiError as exc:
        return {"indicator": indicator, "source": source, "missing": str(exc)[:120]}
    items = (listing or {}).get("items") or []
    if not items:
        return {"indicator": indicator, "source": source, "missing": "no series"}
    preference = PREFERENCES.get((source, indicator), {})

    def score(item):
        value = 0
        if preference.get("item") and item.get("itemCode") == preference["item"]:
            value += 10
        if preference.get("role") and item.get("measureRole") == preference["role"]:
            value += 8
        if item.get("isTotal"):
            value += 4
        if item.get("measureRole") in ("level", "yoy", "index_yoy", "rate"):
            value += 3
        if item.get("frequency") in ("M", "Q"):
            value += 2
        if area and str(item.get("areaCode") or "").upper() == area.upper():
            value += 6
        value += min((item.get("observationCount") or 0) / 1000.0, 2)
        return value
    best = sorted(items, key=score, reverse=True)[0]
    if area and str(best.get("areaCode") or "").upper() != area.upper():
        return {"indicator": indicator, "source": source, "missing": "no series for area %s" % area}
    start = (fa.now_local().date() - fa.dt.timedelta(days=5 * 365)).isoformat()
    try:
        data = get("/macro-economic/series/%s/data" % best["uid"],
                          {"from": start, "limit": 400}, max_age=6 * 3600)
    except fa.ApiError as exc:
        return {"indicator": indicator, "source": source, "missing": str(exc)[:120]}
    observations = ((data or {}).get("observations") or [])[-points:]
    return {
        "source": source,
        "indicator": indicator,
        "uid": best.get("uid"),
        "name": best.get("indicatorName"),
        "item": best.get("itemName"),
        "measure": best.get("measureName"),
        "unit": best.get("unitName"),
        "frequency": best.get("frequency"),
        "area": best.get("areaName"),
        "matched_preference": bool(PREFERENCES.get((source, indicator))),
        "latest": observations[-1] if observations else None,
        "previous": observations[-2] if len(observations) > 1 else None,
        "history": [{"period": o.get("period"), "value": o.get("value")} for o in observations],
    }


def peer_table(icb_code, exclude):
    try:
        symbols = get("/icb/%s/symbols" % icb_code, max_age=86400) or []
    except fa.ApiError:
        return {"missing": "no constituent list for %s" % icb_code}
    symbols = [s for s in symbols if s and s != exclude]
    if not symbols:
        return {"missing": "empty constituent list for %s" % icb_code}

    def one(symbol):
        try:
            rows = get("/symbols/%s/financial-indicators" % symbol, max_age=12 * 3600)
            fundamental = get("/symbols/%s/fundamental" % symbol, max_age=12 * 3600) or {}
        except fa.ApiError:
            return None
        values = {"symbol": symbol, "market_cap_vnd": fundamental.get("marketCap")}
        for item in rows or []:
            key = item.get("shortName") or item.get("name")
            if key in ("P/E", "P/B", "ROE", "ROA", "NIM", "%Nợ xấu"):
                values[key] = item.get("value")
        return values

    rows = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for row in pool.map(one, symbols):
            if row:
                rows.append(row)
    for row in rows:
        row["market_cap_vnd"] = round(row["market_cap_vnd"]) if isinstance(row.get("market_cap_vnd"), (int, float)) else None
    ratio = {}
    for key in ("P/E", "P/B", "ROE", "ROA"):
        series = sorted(row[key] for row in rows if isinstance(row.get(key), (int, float)))
        if series:
            ratio[key] = {"median": round(statistics.median(series), 2), "min": round(series[0], 2), "max": round(series[-1], 2),
                          "n": len(series)}
    caps = sorted(row["market_cap_vnd"] for row in rows if row.get("market_cap_vnd"))
    return {"icb": icb_code, "count": len(rows), "median": ratio,
            "median_market_cap_vnd": round(statistics.median(caps)) if caps else None,
            "total_market_cap_vnd": round(sum(caps)) if caps else None,
            "note": "ICB level 4 constituents, the same scope as the Sector* fields; list may be capped by the API",
            "rows": rows}


def build(symbol, full=False, required_return=0.12):
    sym = symbol.upper()
    cache = 3600
    company = get("/symbols/" + sym)
    if not isinstance(company, dict) or not company.get("symbol"):
        raise fa.ApiError(404, "/symbols/" + sym, "no listing for ticker %s" % sym)
    profile = get("/symbols/%s/profile" % sym, max_age=24 * 3600)
    fundamental = get("/symbols/%s/fundamental" % sym, max_age=cache) or {}
    estimated = get("/symbols/%s/estimated-price" % sym, max_age=24 * 3600)
    annual = get("/symbols/%s/financial-data" % sym, {"type": "Y", "count": 6}, max_age=cache)
    quarterly = get("/symbols/%s/financial-data" % sym, {"type": "Q", "count": 8}, max_age=cache)
    indicators = get("/symbols/%s/financial-indicators" % sym, max_age=cache) or []
    bs = get("/symbols/%s/financial-reports" % sym, {"type": "BS", "period": "Y", "limit": 3}, max_age=24 * 3600)
    inc = get("/symbols/%s/financial-reports" % sym, {"type": "IS", "period": "Q", "limit": 4}, max_age=24 * 3600)
    holders = get("/symbols/%s/holders" % sym, max_age=24 * 3600)
    insiders = get("/symbols/%s/holder-transactions" % sym, max_age=24 * 3600)
    officers = get("/symbols/%s/officers" % sym, max_age=24 * 3600)
    subs = get("/symbols/%s/subsidiaries" % sym, max_age=24 * 3600)
    dividends = get("/symbols/%s/dividends" % sym, max_age=24 * 3600)
    events = get("/symbols/%s/timescale-marks" % sym,
                        {"startDate": (fa.now_local().date() - fa.dt.timedelta(days=730)).isoformat(),
                         "endDate": fa.now_local().date().isoformat()}, max_age=6 * 3600)
    industry = company.get("industryCode")
    sector_stats = None
    sector_history = None
    rrg = None
    if industry:
        try:
            sector_stats = get("/industries/%s/current-stats" % industry, max_age=1800)
            sector_history = get("/industries/%s/historical-stats" % industry,
                                        {"startDate": (fa.now_local().date() - fa.dt.timedelta(days=365)).isoformat(),
                                         "endDate": fa.now_local().date().isoformat()}, max_age=6 * 3600)
            rrg = get("/industries/%s/rrg" % industry,
                             {"startDate": (fa.now_local().date() - fa.dt.timedelta(days=180)).isoformat(),
                              "endDate": fa.now_local().date().isoformat()}, max_age=6 * 3600)
        except fa.ApiError:
            pass
    icb = (company.get("icbCode") or "")[:4]
    mapping = MACRO_MAP.get(icb, GENERIC_MACRO)
    def macro_rows(entries, default_area=None):
        rows = []
        for entry in entries:
            source, indicator, label = entry[0], entry[1], entry[2]
            area = entry[3] if len(entry) > 3 else default_area
            row = resolve_macro(source, indicator, area)
            row["label"] = label
            rows.append(row)
        return rows

    macro = {"icb_group": icb, "mapped": icb in MACRO_MAP,
             "vn": macro_rows(mapping["vn"]),
             "global": macro_rows(mapping["global"])}

    keep = lambda values: {k: v for k, v in values.items() if full or k in CORE_FIELDS}
    raw_years = year_series(annual)
    company_type = (raw_years[-1]["v"].get("CompanyType") if raw_years else None) or "Unknown"
    is_bank = str(company_type).lower() == "bank"
    summary = summarise(per_year(raw_years, is_bank))
    years = per_year(raw_years, is_bank)
    for row, raw in zip(years, raw_years):
        row["values"] = keep(raw["v"])
    quarters = [{"quarter": q.get("quarter"), "year": q.get("year"),
                 "values": {k: (q.get("financialValues") or {}).get(k) for k in QUARTER_FIELDS}}
                for q in (quarterly or [])]
    quarters.sort(key=lambda q: (q.get("year") or 0, q.get("quarter") or 0))
    peers = peer_table(company.get("icbCode"), sym) if company.get("icbCode") else {"missing": "no icb code"}
    scale = {}
    if isinstance(fundamental, dict) and fundamental.get("marketCap"):
        scale["market_cap_vnd"] = round(fundamental["marketCap"])
        if peers.get("total_market_cap_vnd"):
            scale["market_cap_share_of_peers_pct"] = round(
                fundamental["marketCap"] / (peers["total_market_cap_vnd"] + fundamental["marketCap"]) * 100, 2)
        caps = [row.get("market_cap_vnd") for row in peers.get("rows", []) if row.get("market_cap_vnd")]
        if caps:
            scale["rank_by_market_cap"] = 1 + sum(1 for value in caps if value > fundamental["marketCap"])
            scale["peers_count"] = len(caps) + 1
    last_values = (years[-1]["values"] if years else {})
    if last_values.get("SectorNetSale") and last_values.get("NetSale"):
        scale["revenue_share_of_icb_sector_pct"] = round(last_values["NetSale"] / last_values["SectorNetSale"] * 100, 2)
    if last_values.get("SectorProfitAfterTax") and last_values.get("ProfitAfterTax"):
        scale["profit_share_of_icb_sector_pct"] = round(
            last_values["ProfitAfterTax"] / last_values["SectorProfitAfterTax"] * 100, 2)

    bond = resolve_macro("hnx", "gov_bond_benchmark_yield_hnx")
    bond_pct = ((bond.get("latest") or {}).get("value")) if isinstance(bond, dict) else None
    buffett_block = buffett(years, summary, (fundamental or {}).get("marketCap"), bond_pct,
                            required_return, company_type)
    buffett_block["bond_source"] = {"uid": bond.get("uid"), "name": bond.get("name"),
                                    "item": bond.get("item"), "period": (bond.get("latest") or {}).get("period")}

    return {
        "symbol": sym,
        "generated_at": fa.now_local().isoformat(),
        "endpoints": sorted(ENDPOINTS),
        "conventions": {
            "derived": "every derived field ending _pct is percent, everything else is VND or a multiple named _x",
            "financialValues": "raw API ratios such as ROE and GrossMargin are fractions (0.1672 is 16.72%)",
            "indicators": "financial-indicators values such as ROE are already percent (17.48)",
            "price": "price.close_vnd is VND; raw quote rows multiply by their unit",
            "quarters": "ascending, newest last",
            "buffett": "tests are necessary conditions with stated thresholds, not a score to rank companies by",
        },
        "company": company,
        "profile": {k: profile.get(k) for k in ("companyName", "shortName", "internationalName", "icbCode", "industryCode",
                                                "foundedDate", "listingDate", "charterCapital", "numberOfEmployees",
                                                "businessRegistrationNumber", "auditor")} if isinstance(profile, dict) else profile,
        "profile_note": profile.get("companyProfile") if isinstance(profile, dict) else None,
        "fundamental": fundamental,
        "estimated_price": estimated,
        "price": price_block(sym),
        "indicators": indicators,
        "derived": {"company_type": company_type, "annual": years,
                    "summary": summary,
                    "signals": signals(years, summary, company_type),
                    "buffett": buffett_block},
        "quarters": quarters,
        "statements": {"balance_sheet": bs, "income_statement": inc},
        "ownership": {"holders": (holders or [])[:15], "insiders": (insiders or [])[:15],
                      "officers": (officers or [])[:15], "subsidiaries": (subs or [])[:10],
                      "foreign_ownership_pct": round((fundamental or {}).get("foreignOwnership", 0) * 100, 2)
                      if isinstance(fundamental, dict) and fundamental.get("foreignOwnership") is not None else None},
        "dividends": dividends,
        "events": events,
        "industry": {"code": industry,
                     "stats_today": {k: (sector_stats or {}).get(k) for k in (
                         "industryCode", "indexClose", "indexBasic", "totalValue", "pe", "pb",
                         "buyForeignValue", "sellForeignValue")} if isinstance(sector_stats, dict) else sector_stats,
                     "history_tail": [{"date": (r.get("date") or "")[:10], "close": r.get("indexClose"),
                                       "turnover": r.get("totalValue")} for r in (sector_history or [])[-30:]],
                     "rrg_tail": [{"date": (r.get("date") or "")[:10], "rs": r.get("rs"), "rm": r.get("rm")}
                                  for r in (rrg or [])[:30]] if isinstance(rrg, list) else None},
        "peers": peers,
        "scale": scale,
        "macro": macro,
    }


def main(argv):
    parser = argparse.ArgumentParser(prog="fa-pack", description="One company, every series a report needs")
    parser.add_argument("symbol")
    parser.add_argument("--out", help="write to this file instead of stdout")
    parser.add_argument("--full", action="store_true", help="carry all ~300 financial fields instead of the core set")
    parser.add_argument("--refresh", action="store_true", help="bypass the disk cache, for use after a filing")
    parser.add_argument("--required-return", type=float, default=0.12,
                        help="discount rate for the no growth owner earnings bound, default 0.12")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)
    global REFRESH
    REFRESH = args.refresh
    try:
        if not 0.05 <= args.required_return <= 0.30:
            raise SystemExit("--required-return must be between 0.05 and 0.30")
        pack = build(args.symbol, args.full, args.required_return)
    except fa.ApiError as exc:
        json.dump({"error": str(exc), "status": exc.status, "endpoint": exc.path}, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 1
    payload = json.dumps(pack, ensure_ascii=False, indent=2 if args.pretty else None)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(payload)
        size = len(payload.encode()) / 1024.0
        print("%s: %s %s, %.0f KB" % (args.out, args.symbol.upper(), pack.get("company", {}).get("name", ""), size), file=sys.stderr)
    else:
        sys.stdout.write(payload + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
