#!/usr/bin/env python3
"""Unit tests for the pure parts of fa.py and pack.py. No network.

    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import fa  # noqa: E402
import pack  # noqa: E402


class TestDates(unittest.TestCase):
    def test_absolute_date_is_trimmed(self):
        self.assertEqual(fa.iso_day("2025-01-31T00:00:00"), "2025-01-31")

    def test_relative_offsets(self):
        today = fa.now_local().date()
        self.assertEqual(fa.iso_day("today"), today.isoformat())
        self.assertEqual(fa.iso_day("-30d"), (today - fa.dt.timedelta(days=30)).isoformat())
        self.assertEqual(fa.iso_day("-2m"), (today - fa.dt.timedelta(days=60)).isoformat())
        self.assertEqual(fa.iso_day("-1y"), (today - fa.dt.timedelta(days=365)).isoformat())

    def test_empty(self):
        self.assertIsNone(fa.iso_day(None))
        self.assertIsNone(fa.iso_day(""))

    def test_negative_offset_gluing(self):
        self.assertEqual(fa.glue_negative_offsets(["--from", "-10d"]), ["--from=-10d"])
        self.assertEqual(fa.glue_negative_offsets(["--to", "-6m", "--x"]), ["--to=-6m", "--x"])

    def test_gluing_leaves_absolute_dates_and_flags_alone(self):
        argv = ["price", "--from", "2025-01-01", "--to", "today"]
        self.assertEqual(fa.glue_negative_offsets(argv), argv)


class TestChange(unittest.TestCase):
    def test_percent_against_reference(self):
        rows = [{"priceClose": 110.0, "priceBasic": 100.0}]
        fa.add_change(rows)
        self.assertEqual(rows[0]["changePercent"], 10.0)

    def test_zero_reference_is_skipped(self):
        rows = [{"priceClose": 110.0, "priceBasic": 0}]
        fa.add_change(rows)
        self.assertNotIn("changePercent", rows[0])

    def test_missing_close_is_skipped(self):
        rows = [{"priceBasic": 100.0}]
        fa.add_change(rows)
        self.assertNotIn("changePercent", rows[0])

    def test_sector_keys(self):
        rows = [{"indexClose": 99.0, "indexBasic": 100.0}]
        fa.add_change(rows, "indexClose", "indexBasic")
        self.assertEqual(rows[0]["changePercent"], -1.0)


class TestWhere(unittest.TestCase):
    FIELDS = ["P/E", "P/B", "ROE", "ROA"]

    def test_parse(self):
        clauses = fa.parse_where("P/E<15,ROE>=18", self.FIELDS)
        self.assertEqual(clauses, [("P/E", "<", "15"), ("ROE", ">=", "18")])

    def test_field_matching_ignores_case_and_punctuation(self):
        self.assertEqual(fa.match_field("pe", self.FIELDS), "P/E")
        self.assertEqual(fa.match_field("P/E", self.FIELDS), "P/E")
        self.assertIsNone(fa.match_field("EV/EBITDA", self.FIELDS))

    def test_unknown_field_exits(self):
        with self.assertRaises(SystemExit):
            fa.parse_where("EV/EBITDA<5", self.FIELDS)

    def test_matches_where_treats_missing_as_no_match(self):
        clauses = [("P/E", "<", "15")]
        self.assertTrue(fa.matches_where({"P/E": 10}, clauses))
        self.assertFalse(fa.matches_where({"P/E": 20}, clauses))
        self.assertFalse(fa.matches_where({"P/B": 1}, clauses))

    def test_text_values_do_not_crash(self):
        self.assertFalse(fa.matches_where({"P/E": "n/a"}, [("P/E", "<", "15")]))


class TestNumbers(unittest.TestCase):
    def test_fraction_to_percent(self):
        self.assertEqual(pack.fraction_pct(0.1672), 16.72)
        self.assertIsNone(pack.fraction_pct(None))

    def test_cagr(self):
        self.assertAlmostEqual(pack.cagr(100, 121, 2), 10.0, places=2)
        self.assertIsNone(pack.cagr(-5, 121, 2))
        self.assertIsNone(pack.cagr(0, 100, 2))
        self.assertIsNone(pack.cagr(100, 121, 0))

    def test_division_guards(self):
        self.assertIsNone(pack.div(10, 0))
        self.assertIsNone(pack.div(None, 5))
        self.assertEqual(pack.pct(50, 200), 25.0)


class TestYearSeries(unittest.TestCase):
    def test_annual_only_and_sorted(self):
        rows = [
            {"year": 2025, "quarter": 0, "financialValues": {"NetSale": 3}},
            {"year": 2025, "quarter": 3, "financialValues": {"NetSale": 1}},
            {"year": 2024, "quarter": 0, "financialValues": {"NetSale": 2}},
        ]
        out = pack.year_series(rows)
        self.assertEqual([r["year"] for r in out], [2024, 2025])
        self.assertEqual(out[-1]["v"]["NetSale"], 3)


def year(y, revenue, profit, capex, cfo, fcf, shares, plan, equity, debt, cash, asset):
    return {
        "year": y,
        "profit_before_tax": profit * 1.25,
        "revenue": revenue, "gross_profit": revenue * 0.2, "operating_profit": profit * 1.2,
        "net_profit": profit, "parent_profit": profit, "ebit": profit * 1.3, "ebitda": None,
        "total_asset": asset, "equity": equity, "gross_debt": debt, "interest_bearing_debt": debt,
        "cash": cash, "net_debt": debt - cash, "capex": capex, "depreciation": capex * 0.5,
        "cfo": cfo, "fcf": fcf, "fx_effect": 0, "shares": shares, "eps": None,
        "interest_expense": profit * 0.1, "financial_expense": profit * 0.1,
        "cash_dividend": 0, "stock_dividend": 0, "payout_ratio_pct": 0,
        "plan_profit": plan, "plan_revenue": None,
        "gross_margin_pct": 20.0, "fcf_margin_pct": None, "capex_intensity_pct": 10.0,
        "fixed_asset_ratio_pct": 40.0, "interest_coverage_x": 13.0,
        "net_debt_to_equity_x": (debt - cash) / equity if equity else None,
        "roe_pct": 10.0, "roa_pct": 5.0, "non_interest_financial_cost": 0,
        "equity_to_asset_pct": 50.0, "customer_loan": None, "customer_deposit": None,
        "nim_pct": None, "cir_pct": None, "npl_pct": None, "car_pct": None, "ldr_pct": None,
        "values": {"ShortTermInterestBearingDebt": debt * 0.5, "LongTermInterestBearingDebt": debt * 0.5},
        "owner_earnings": (cfo - min(capex, capex * 0.5)) if cfo is not None else None,
        "owner_earnings_margin_pct": None,
        "market_cap_at_period_end": asset * 2,
        "roic_pct": 12.0,
        "gross_margin_sector_pct": 18.0,
        "sector_roe_pct": 11.0,
    }


class TestSummarise(unittest.TestCase):
    def setUp(self):
        self.years = [
            year(2021, 1000, 100, 50, 150, 100, 100, 80, 500, 200, 50, 1000),
            year(2022, 1100, 120, 60, 100, 40, 100, 100, 520, 210, 50, 1100),
            year(2023, 1210, 90, 80, -20, -100, 120, 120, 540, 260, 40, 1200),
        ]

    def test_fcf_shape(self):
        summary = pack.summarise(self.years)
        self.assertEqual(summary["fcf_years_positive"], 2)
        self.assertEqual(summary["fcf_years_total"], 3)
        self.assertEqual(summary["fcf_sign_changes"], 1)

    def test_plan_comparison(self):
        summary = pack.summarise(self.years)
        self.assertEqual(summary["plan_years"], 3)
        self.assertAlmostEqual(summary["plan_hit_rate_pat_pct"], 66.7, places=1)
        self.assertAlmostEqual(summary["plan_hit_rate_pbt_pct"], 66.7, places=1)

    def test_plan_basis_is_ambiguous_when_no_basis_matches(self):
        summary = pack.summarise(self.years)
        self.assertEqual(summary["plan_basis"], "ambiguous")
        for pair in summary["plan_vs_actual"]:
            self.assertIn("delta_pat_pct", pair)
            self.assertIn("delta_pbt_pct", pair)

    def test_dilution(self):
        summary = pack.summarise(self.years)
        self.assertEqual(summary["share_count_change_pct"], 20.0)

    def test_growth_needs_enough_periods(self):
        self.assertIsNone(pack.summarise(self.years)["profit_cagr_3y_pct"])
        longer = [year(y, 1000, 100, 50, 150, 100, 100, 80, 500, 200, 50, 1000)
                  for y in (2020, 2021, 2022, 2023)]
        self.assertIsNotNone(pack.summarise(longer)["profit_cagr_3y_pct"])
        self.assertIsNone(pack.summarise(longer)["profit_cagr_5y_pct"])


class TestPerYear(unittest.TestCase):
    def test_fcf_falls_back_to_cfo_minus_capex(self):
        rows = pack.year_series([{"year": 2025, "quarter": 0, "financialValues": {
            "NetSale": 1000, "CashflowFromOperatingActivity": 200, "CAPEX": 50,
            "TotalAsset": 1000, "TotalStockHolderEquity": 400, "TotalDebt": 100}}])
        out = pack.per_year(rows)
        self.assertEqual(out[0]["fcf"], 150)

    def test_bank_has_no_net_debt(self):
        rows = pack.year_series([{"year": 2025, "quarter": 0, "financialValues": {
            "CompanyType": "Bank", "TotalRevenue": 1000, "TotalAsset": 10000,
            "TotalDebt": 9000, "TotalStockHolderEquity": 900, "NIM": 0.03}}])
        out = pack.per_year(rows, is_bank=True)
        self.assertIsNone(out[0]["net_debt"])
        self.assertIsNone(out[0]["gross_debt"])
        self.assertEqual(out[0]["nim_pct"], 3.0)

    def test_ratios_are_converted_from_fractions(self):
        rows = pack.year_series([{"year": 2025, "quarter": 0, "financialValues": {
            "NetSale": 1000, "TotalAsset": 2000, "TotalStockHolderEquity": 1000,
            "ROE": 0.1672, "PayoutRatio": 0.2}}])
        out = pack.per_year(rows)
        self.assertEqual(out[0]["roe_pct"], 16.72)
        self.assertEqual(out[0]["payout_ratio_pct"], 20.0)


class TestSignals(unittest.TestCase):
    def base_summary(self, **overrides):
        summary = {
            "fcf_years_positive": 4, "fcf_years_total": 5, "fcf_coefficient_of_variation": 0.4,
            "fcf_sign_changes": 1, "capex_intensity_avg_pct": 6.0, "capex_to_depreciation_last": 1.2,
            "share_count_change_pct": 5.0, "profit_cagr_5y_pct": 9.0, "plan_years": 5,
            "plan_hit_rate_pct": 80.0, "plan_vs_actual": [], "fx_effect_sum": 0,
            "non_interest_financial_cost_sum": 0,
        }
        summary.update(overrides)
        return summary

    def rows(self):
        return [year(2024, 1000, 100, 30, 120, 90, 100, 90, 500, 100, 200, 1000),
                year(2025, 1100, 120, 40, 140, 100, 105, 110, 520, 120, 220, 1100)]

    def test_labels(self):
        out = pack.signals(self.rows(), self.base_summary(), "General")
        self.assertEqual(out["fcf"]["label"], "stable_positive")
        self.assertEqual(out["capex"]["label"], "moderate")
        self.assertEqual(out["balance_sheet"]["label"], "net_cash")
        self.assertEqual(out["dilution"]["label"], "share_count_grew")
        self.assertEqual(out["promises"]["label"], "plans_roughly_met")

    def test_thresholds(self):
        heavy = pack.signals(self.rows(), self.base_summary(capex_intensity_avg_pct=15.0), "General")
        light = pack.signals(self.rows(), self.base_summary(capex_intensity_avg_pct=2.0), "General")
        self.assertEqual(heavy["capex"]["label"], "asset_heavy")
        self.assertEqual(light["capex"]["label"], "asset_light")

    def test_fcf_negative(self):
        out = pack.signals(self.rows(), self.base_summary(fcf_years_positive=1, fcf_years_total=5), "General")
        self.assertEqual(out["fcf"]["label"], "negative")

    def test_bank_labels(self):
        out = pack.signals(self.rows(), self.base_summary(), "Bank")
        self.assertEqual(out["fcf"]["label"], "not_applicable_for_bank")
        self.assertEqual(out["balance_sheet"]["label"], "bank")
        self.assertEqual(out["rate_sensitivity"]["label"], "bank")

    def test_rate_shock_is_one_point_of_short_term_debt(self):
        out = pack.signals(self.rows(), self.base_summary(), "General")
        detail = out["rate_sensitivity"]
        expected = 60.0 * 0.01 * 100 / 120
        self.assertAlmostEqual(detail["one_point_cost_pct_of_profit"], round(expected, 1), places=1)

    def test_promises_without_years(self):
        out = pack.signals(self.rows(), self.base_summary(plan_years=1), "General")
        self.assertEqual(out["promises"]["label"], "insufficient_years")

    def test_dividend_labels(self):
        rows = [year(y, 1000, 100, 30, 120, 90, 100, 90, 500, 100, 200, 1000)
                for y in (2021, 2022, 2023, 2024, 2025)]
        for row in rows:
            row["cash_dividend"] = 500
        regular = pack.signals(rows, self.base_summary(), "General")
        self.assertEqual(regular["dividends"]["label"], "regular_cash")
        for row in rows:
            row["cash_dividend"] = 0
            row["stock_dividend"] = 10
        stock = pack.signals(rows, self.base_summary(), "General")
        self.assertEqual(stock["dividends"]["label"], "stock_only")
        for row in rows:
            row["stock_dividend"] = 0
        none = pack.signals(rows, self.base_summary(), "General")
        self.assertEqual(none["dividends"]["label"], "none")


class TestBuffett(unittest.TestCase):
    def rows(self, **overrides):
        base = [year(y, 1000, 100, 40, 160, 120, 100, 90, 500, 100, 50, 1000)
                for y in (2020, 2021, 2022, 2023, 2024, 2025)]
        for row in base:
            row.update(overrides.get("row", {}))
        return base

    def summary(self, rows, **overrides):
        summary = pack.summarise(rows)
        summary.update(overrides)
        return summary

    def build(self, rows, summary=None, market_cap=1000.0, bond=4.0, required=0.12):
        return pack.buffett(rows, summary or self.summary(rows), market_cap, bond, required, "General")

    def test_owner_earnings_uses_maintenance_capex(self):
        rows = self.rows()
        block = self.build(rows)
        # cfo 160, capex 40, depreciation 20 -> maintenance 20 -> owner earnings 140
        self.assertEqual(block["owner_earnings"]["per_year"][-1]["owner_earnings"], 140)
        self.assertEqual(block["owner_earnings"]["average_3y_vnd"], 140)

    def test_one_dollar_test(self):
        rows = self.rows()
        for index, row in enumerate(rows):
            row["market_cap_at_period_end"] = 1000 + index * 100  # 1000 -> 1500
        block = self.build(rows)
        detail = block["one_dollar_test"]
        # retained = 6 x 100 profit, no cash dividends = 600, value created 500
        self.assertEqual(detail["retained_vnd"], 600)
        self.assertEqual(detail["market_value_change_vnd"], 500)
        self.assertEqual(detail["label"], "fails")
        self.assertLess(detail["value_per_dollar_retained"], 1)

    def test_one_dollar_test_not_applicable_without_retained_earnings(self):
        rows = self.rows()
        for row in rows:
            row["cash_dividend"] = 100000  # pays out more than it earns
        block = self.build(rows)
        self.assertEqual(block["one_dollar_test"]["label"], "not_applicable")

    def test_moat_score(self):
        rows = self.rows()
        for row in rows:
            row["roic_pct"] = 20.0
            row["roe_pct"] = 22.0
            row["gross_margin_pct"] = 30.0
            row["gross_margin_sector_pct"] = 25.0
        summary = self.summary(rows, gross_margin_stdev_pct=1.5)
        block = self.build(rows, summary)
        self.assertEqual(block["moat"]["score"], 4)
        self.assertEqual(block["moat"]["label"], "durable")

    def test_moat_none_when_returns_lag(self):
        rows = self.rows()
        for row in rows:
            row["roic_pct"] = 5.0
            row["roe_pct"] = 6.0
            row["gross_margin_pct"] = 10.0
            row["gross_margin_sector_pct"] = 20.0
        summary = self.summary(rows, gross_margin_stdev_pct=6.0)
        block = self.build(rows, summary)
        self.assertEqual(block["moat"]["score"], 0)
        self.assertEqual(block["moat"]["label"], "none")

    def test_predictability(self):
        rows = self.rows()
        summary = self.summary(rows, fcf_sign_changes=0, gross_margin_stdev_pct=1.0)
        block = self.build(rows, summary)
        self.assertEqual(block["predictability"]["label"], "predictable")

    def test_red_flags(self):
        rows = self.rows()
        for row in rows:
            row["interest_coverage_x"] = 1.5
            row["net_debt_to_equity_x"] = 3.0
        summary = self.summary(rows, fcf_years_positive=1, fcf_years_total=5, fcf_sign_changes=3)
        block = self.build(rows, summary)
        names = [flag["flag"] for flag in block["red_flags"]]
        self.assertTrue(any("interest cover" in name for name in names))
        self.assertTrue(any("net debt" in name for name in names))
        self.assertEqual(block["red_flag_label"], "avoid")

    def test_checklist_marks_ambiguous_plan_as_unknown(self):
        rows = self.rows()
        summary = self.summary(rows, plan_basis="ambiguous", plan_years=5, plan_hit_rate_pct=20.0)
        block = self.build(rows, summary)
        plan = next(item for item in block["tests"] if "profit plan" in item["test"])
        self.assertEqual(plan["passed"], "unknown")

    def test_score_counts_only_computable_tests(self):
        rows = self.rows()
        summary = self.summary(rows, plan_basis="ambiguous")
        block = self.build(rows, summary)
        self.assertLessEqual(block["score"]["computable"], block["score"]["total_tests"])
        self.assertLessEqual(block["score"]["passed"], block["score"]["computable"])

    def test_valuation_bounds(self):
        rows = self.rows()
        block = self.build(rows, market_cap=10000.0, bond=4.0, required=0.10)
        valuation = block["valuation"]
        # 140 owner earnings at a 10% required return is 1400 of no growth value
        self.assertAlmostEqual(valuation["no_growth_value_vnd"], 1400, places=0)
        self.assertAlmostEqual(valuation["price_above_no_growth_value_pct"], 614.3, places=1)

    def test_bank_gets_bank_specific_tests(self):
        rows = self.rows()
        for row in rows:
            row["nim_pct"] = 3.0
            row["npl_pct"] = 1.0
            row["equity_to_asset_pct"] = 9.0
        block = pack.buffett(rows, self.summary(rows, plan_basis="ambiguous"), 1000.0, 4.0, 0.12, "Bank")
        balance = next(item for item in block["tests"] if "balance sheet" in item["test"])
        self.assertTrue(balance["passed"])


class TestFieldSet(unittest.TestCase):
    def test_core_fields_are_unique(self):
        self.assertEqual(len(pack.CORE_FIELDS), len(set(pack.CORE_FIELDS)))

    def test_macro_map_entries_are_well_formed(self):
        for code, mapping in pack.MACRO_MAP.items():
            self.assertEqual(len(code), 4)
            for side in ("vn", "global"):
                self.assertTrue(mapping[side], code)
                for entry in mapping[side]:
                    self.assertIn(len(entry), (3, 4), (code, entry))
                    self.assertGreaterEqual(len(entry[0]), 2)


if __name__ == "__main__":
    unittest.main()
