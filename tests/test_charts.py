#!/usr/bin/env python3
"""Tests for the SVG chart maths and the report builders. No network."""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import chart as C  # noqa: E402
import report as R  # noqa: E402


class TestNumbers(unittest.TestCase):
    def test_vietnamese_separators(self):
        self.assertEqual(C.vi_number(1234567.891, 1), "1.234.567,9")
        self.assertEqual(C.vi_number(-9876543, 0), "-9.876.543")
        self.assertEqual(C.vi_number(999, 0), "999")
        self.assertEqual(C.vi_number(0, 2), "0,00")

    def test_missing_values_are_labelled(self):
        self.assertEqual(C.vi_number(None), "n/a")
        self.assertEqual(C.fmt_vnd(float("nan")), "n/a")

    def test_scaled_money(self):
        self.assertEqual(C.fmt_vnd(1.5e12), "1,5 nghìn tỷ")
        self.assertEqual(C.fmt_vnd(2.0e9), "2 tỷ")
        self.assertEqual(C.fmt_vnd(-3.4e9), "-3 tỷ")
        self.assertEqual(C.fmt_vnd(5e6), "5 triệu")

    def test_percent_and_multiple(self):
        self.assertEqual(C.fmt_pct(17.484), "17,5%")
        self.assertEqual(C.fmt_x(0.7812), "0,78x")
        self.assertEqual(C.fmt_pct(None), "n/a")

    def test_dates(self):
        self.assertEqual(C.fmt_day("2026-12-08T00:00:00"), "08/12/2026")
        self.assertEqual(C.fmt_day(None), "n/a")


class TestTicks(unittest.TestCase):
    def test_covers_the_range(self):
        ticks = C.nice_ticks(3, 87)
        self.assertLessEqual(ticks[0], 3)
        self.assertGreaterEqual(ticks[-1], 87)
        self.assertEqual(ticks, sorted(ticks))
        self.assertLessEqual(len(ticks), 12)

    def test_flat_series_still_gets_ticks(self):
        ticks = C.nice_ticks(5, 5)
        self.assertGreater(ticks[-1], ticks[0])

    def test_garbage_input(self):
        self.assertEqual(C.nice_ticks(None, None), [0, 1])

    def test_domain_includes_zero_without_crossing_it(self):
        low, high, ok = C.domain([10, 20, 30], zero=True)
        self.assertTrue(ok)
        self.assertEqual(low, 0)
        self.assertGreater(high, 30)
        low, high, _ = C.domain([-30, -10], zero=True)
        self.assertEqual(high, 0)
        self.assertLess(low, -30)

    def test_domain_keeps_both_signs_when_data_does(self):
        low, high, _ = C.domain([-5, 5], zero=True)
        self.assertLess(low, -5)
        self.assertGreater(high, 5)

    def test_empty_domain(self):
        self.assertEqual(C.domain([]), (0, 1, False))


class TestCharts(unittest.TestCase):
    def test_line_chart_has_a_path_and_no_nan(self):
        svg = C.line_chart([{"name": "a", "color": C.TEAL,
                             "points": [("2021", 1.0), ("2022", 2.0), ("2023", None), ("2024", 3.0)]}])
        self.assertIn("<svg", svg)
        self.assertIn("polyline", svg)
        self.assertNotIn("NaN", svg)
        self.assertNotIn("None", svg)

    def test_line_chart_empty(self):
        svg = C.line_chart([{"name": "a", "color": C.TEAL, "points": []}])
        self.assertIn("Không có dữ liệu", svg)

    def test_bar_chart_draws_one_rect_per_value(self):
        svg = C.bar_chart(["2021", "2022", "2023"],
                          [{"name": "a", "color": C.TEAL, "values": [10, -5, None]}])
        self.assertEqual(svg.count("<rect"), 2)
        self.assertIn("<svg", svg)

    def test_bar_chart_labels_need_room(self):
        wide = C.bar_chart(["2021", "2022"],
                           [{"name": "a", "color": C.TEAL, "values": [10, 20]}],
                           width=680)
        self.assertIn("10", wide)
        narrow = C.bar_chart([str(y) for y in range(2000, 2018)],
                             [{"name": "a", "color": C.TEAL, "values": list(range(18))}],
                             width=680)
        self.assertNotIn(">12<", narrow)

    def test_scatter_skips_bad_points(self):
        svg = C.scatter_chart([
            {"x": 10, "y": 20, "label": "AAA"},
            {"x": None, "y": 5, "label": "BBB"},
            {"x": float("nan"), "y": 5, "label": "CCC"},
        ], highlight="AAA")
        self.assertEqual(svg.count("<circle"), 1)
        self.assertIn("AAA", svg)

    def test_sparkline_handles_flat_and_short_series(self):
        flat = C.sparkline([3, 3, 3])
        self.assertIn("polyline", flat)
        self.assertIn("<svg", C.sparkline([1, 2]))
        self.assertNotIn("polyline", C.sparkline([1]))

    def test_html_is_escaped(self):
        svg = C.line_chart([{"name": "<script>", "color": C.TEAL, "points": [("a&b", 1), ("c", 2)]}])
        self.assertNotIn("<script>", svg)


class TestReportValues(unittest.TestCase):
    def test_dict_values_never_leak_repr(self):
        text = R.fmt_value({"roic_median_pct": 8.78, "capex_intensity_avg_pct": 14.85})
        self.assertNotIn("{", text)
        self.assertIn("ROIC trung vị", text)
        self.assertIn("8,78", text)

    def test_scalars_and_bools(self):
        self.assertEqual(R.fmt_value(12.345), "12,35")
        self.assertEqual(R.fmt_value(True), "có")
        self.assertEqual(R.fmt_value(None), "")

    def test_verdict_labels(self):
        pack = {"derived": {"buffett": {"score": {"passed": 6, "computable": 7},
                                        "moat": {"label": "durable"}, "predictability": {"label": "predictable"},
                                        "one_dollar_test": {"value_per_dollar_retained": 2.0},
                                        "valuation": {"spread_over_bond_pct": 3.0}},
                            "signals": {"capex": {"label": "asset_light"}}}}
        self.assertEqual(R.auto_verdict(pack)[0], "Qua vòng lọc")

        pack["derived"]["buffett"]["valuation"]["spread_over_bond_pct"] = -1.0
        self.assertEqual(R.auto_verdict(pack)[0], "Đúng doanh nghiệp, sai giá")

        pack["derived"]["buffett"]["moat"]["label"] = "none"
        pack["derived"]["signals"]["capex"]["label"] = "asset_heavy"
        self.assertEqual(R.auto_verdict(pack)[0], "Không đạt")

        empty = {"derived": {"buffett": {"score": {"passed": 0, "computable": 0}}}}
        self.assertEqual(R.auto_verdict(empty)[0], "Thiếu dữ liệu")

    def test_html_builds_from_a_minimal_pack(self):
        pack = {
            "symbol": "TST", "generated_at": "2026-12-08T10:00:00+07:00",
            "company": {"name": "Test <Co>", "exchange": "HSX", "icbCode": "30101010"},
            "fundamental": {}, "price": {"close_vnd": 1000, "as_of": "2026-12-08", "series": []},
            "derived": {"annual": [], "summary": {}, "signals": {}, "buffett": {}},
            "peers": {}, "macro": {}, "endpoints": [], "conventions": {},
        }
        page = R.build_html(pack)
        self.assertIn("<!DOCTYPE html>", page)
        self.assertIn("Test &lt;Co&gt;", page)
        self.assertNotIn("<script>", page)
        json.dumps(pack)  # the pack itself must stay serialisable


if __name__ == "__main__":
    unittest.main()
