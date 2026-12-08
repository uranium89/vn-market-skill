# Buffett lens

**Goal.** Decide whether a company belongs in a small, long held set, or in the too hard pile, using the tests in `references/buffett-munger-checklist.md` and the data already in the pack.

This is a filter, not a recommendation. It ends with a verdict and the reason, never with a price target.

## Step 0, the gate

```bash
python3 scripts/pack.py HPG --out /tmp/HPG.json
python3 scripts/report.py /tmp/HPG.json --out HPG.html
```

The HTML puts the seven tests, the red flags, the peer valuation map and the owner earnings charts on one page. Use it as the annex to the written verdict.

Read `company`, `profile_note`, `segments` if present, and `indicators`. Then write three sentences, in the reader's language:

1. How the company makes money.
2. Who pays it, and why they keep paying.
3. What would still be true about this business in ten years.

If you cannot write the third sentence without hand waving, the verdict is `Quá khó` and the analysis stops. Do not run the remaining tests to dress up a business you do not understand. Name the specific unknown and the document that would resolve it.

## Step 1, the tests

Read `derived.buffett.tests`. It is a list of `{test, passed, value, threshold}`. `passed` is `true`, `false`, or `"unknown"`, and `score` counts only the computable ones.

Render it as a table with the value beside every verdict. Vietnamese labels:

| Kết quả | Nghĩa |
|---|---|
| Đạt | vượt ngưỡng, có số liệu |
| Không đạt | dưới ngưỡng, có số liệu |
| Chưa rõ | nguồn không đủ để kết luận |

Do not turn the score into a percentage. Seven tests, six computable, four passed is a sentence, not a grade.

## Step 2, the four core blocks

Each block carries its own numbers, so quote them rather than recomputing.

- **`buffett.moat`**: score out of 4, median ROIC, median ROE, years with gross margin above the ICB sector, margin standard deviation. Say which point failed. A retail chain with 3 points from margins and one failed ROIC test has a different story from one scoring 4.
- **`buffett.owner_earnings`**: the per year series, the three year average, and the yield. Compare with reported profit in the same year. The gap is growth capex.
- **`buffett.one_dollar_test`**: window, retained, value created, ratio. If it fails, say what the retained money bought: capacity, working capital, an acquisition, or nothing visible.
- **`buffett.predictability`**: the four components. If the label is `unpredictable`, the report cannot value the business and says so.

## Step 3, invert

Read `buffett.red_flags`. For each flag, write one line: the number, the mechanism, and whether the current cycle explains it.

Then add the two risks no field can show, with the check that would confirm them:

- customer or product concentration, from the annual report segment note
- related party exposure, from `fa subsidiaries`, `fa holders`, and the related party note

A cyclical at the bottom shows several flags at once. That is the situation where the inversion matters most, because the flags describe the past and the price describes the future.

## Step 4, price

Read `buffett.valuation`.

- `owner_earnings_yield_pct` against `bond_10y_pct` and `spread_over_bond_pct`.
- `no_growth_value_vnd` at the required return, and `price_above_no_growth_value_pct`.

Say the bound for what it is: a no growth floor that treats all growth capex as discretionary. A company building a plant that earns 20% will look expensive against it, correctly, because the value is in the plant.

Then answer the only price question that matters here: what has to be true for the current price to be a bargain, and how many years of it does the reader have to wait.

## Step 5, management, as facts

- Profit plan against result: `plan_basis`. If `ambiguous`, show both hit rates and say the AGM resolution settles it.
- Dividends: `signals.dividends`. Cash years, stock years, payout.
- Share growth: `signals.dilution`. Share change, bonus implied growth, the gap. No verdict without the issue price.
- Insider activity: `ownership.insiders`, with volumes and dates. The direction code is undocumented, so describe the filing, not the intent.

## Step 6, verdict

One of four, with the reason in two sentences.

| Verdict | When |
|---|---|
| `Qua vòng lọc` | the business is understandable, moat at least narrow, owner earnings positive, one dollar test passes, and the price is not obviously above the no growth bound |
| `Đúng doanh nghiệp, sai giá` | the tests pass and the price does not. Name the price or the owner earnings yield that would change it, without pretending to precision |
| `Quá khó` | the business cannot be forecast, or a decisive fact is missing. Name the fact |
| `Không đạt` | a structural test fails: no moat with capital intensity, negative owner earnings, or leverage that cannot survive a bad year |

A fifth case is common and should be said: `Đạt một phần`, with the two tests that failed and why they might not matter for this specific business.

## Output

```
CÔNG TY: <tên> (<ticker>)   Ngày dữ liệu: <YYYY-MM-DD>
0. Hiểu doanh nghiệp: <3 câu>
1. Bảng 7 kiểm tra: đạt / không đạt / chưa rõ, kèm số
2. Lợi thế cạnh tranh: <điểm>, <điểm nào trượt>
3. Lợi nhuận của chủ sở hữu: <số>, <chênh lệch so với lợi nhuận báo cáo>
4. Một đô la giữ lại: <tỷ lệ>, <cửa sổ>
5. Đảo ngược: <các dấu hiệu>, <cơ chế>
6. Giá: <spread so với TPCP 10 năm>, <chênh so với giá trị không tăng trưởng>
7. Ban lãnh đạo: <kế hoạch, cổ tức, pha loãng>
8. Kết luận: <một trong bốn>, <lý do>, <điều kiện đổi ý>
```

## Rules

- Never write what Buffett or Munger would do. Write what the tests show.
- No price target. A bound and a condition are enough.
- State the window on every cumulative number.
- Check liquidity before anything else if the reader might act: `price.median_turnover_20d_vnd`.
- If the report is for a bank, say that owner earnings, FCF and the one dollar test are weaker signals there, and lean on ROE against the sector, NIM, NPL and CAR.
- This is research about public data. It is not investment advice.
