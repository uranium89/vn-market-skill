# Company report, eleven questions

**Goal.** Produce a dated, sourced company report that answers eleven fixed questions, states which answers are measured and which are inference, and names the data that is missing.

## Build the pack first

```bash
python3 scripts/pack.py HPG --out /tmp/HPG.json --pretty
python3 scripts/pack.py HPG --refresh --out /tmp/HPG.json   # right after a filing
```

One call, one file, 20 to 40 seconds cold depending on the peer group size. It carries the company row, profile, valuation, one year of price with 52 week position and turnover, six years of annual financials, eight quarters, the 20 indicator ratios, the balance sheet and income summary, ownership, dividends, the two year event timeline, industry stats, the ICB level 4 peer table, and the macro series mapped to the industry. `derived` already contains the arithmetic: capex intensity, free cash flow stability, dilution, plan versus actual profit, interest coverage, and for banks the loan, deposit, NIM, CIR, NPL, and CAR path.

If the reader wants a value investing view, run `playbooks/buffett-lens.md` on the same pack. It adds the moat, owner earnings, one dollar retained, predictability and inversion tests from `references/buffett-munger-checklist.md`. This playbook answers what happened and what it means; that one answers whether the business earns its place.

Render the visual report next. It is the appendix the reader will actually look at.

```bash
python3 scripts/report.py /tmp/HPG.json --out HPG.html
```

The HTML is self contained: inline SVG, inline CSS, no JavaScript, no network, print friendly to A4. It draws the price and turnover, revenue and profit bars against margin and ROE lines, FCF against owner earnings, the peer valuation map, and the industry index, then lays out the Buffett test table, red flags, macro series, ownership, dividends, events and the endpoint appendix. Charts take their numbers from the same pack, so a chart cannot disagree with a table.

Check the rendered file before sending it. `python3 -c "..."` is not needed. Open it, look at the axes, and confirm the first and last labels are real dates and the bars are not clipped. If a chart shows `Không có dữ liệu`, that is a data gap to report, not a rendering bug.

Read the pack. `derived.signals` holds the verdict inputs as labelled rules: `fcf`, `capex`, `dividends`, `balance_sheet`, `dilution`, `promises`, `rate_sensitivity`, `fx_sensitivity`. Each label ships with the numbers behind it. Start from the label, then explain it, and say when the label is wrong for this company.

Do not recompute what it already computed, and do not replace a pack number with a remembered one.

```bash
fa price HPG --from -2y --vnd --change      # when the report needs a specific window
fa financials HPG --count 6 --fields ...     # when the pack trimmed a field you need
fa get /symbols/HPG/financial-data-by-period --query year=2025 --query quarter=0
```

## Answer format

Every answer uses the same four lines. Vietnamese headings are in `references/report-template.md`.

1. **Kết luận**: one of `Ủng hộ`, `Trung tính`, `Bất lợi`, or `Không đủ dữ liệu`.
2. **Bằng chứng**: two to five dated numbers with the pack path or command that produced them.
3. **Diễn giải**: the mechanism, labelled `inferred`.
4. **Điều kiện bác bỏ**: the number or event that would flip the answer.

Confidence is `cao`, `trung bình`, or `thấp`. Add it only where it changes what the reader does.

## Q1. World macro and the industry

Data: `pack.macro.global` (US policy rate, China PMI, China PPI, China property sales, China fixed asset investment, US PMI), plus `fa macro events --scope global --exposure high`.

Method: three channels, each answered separately.

- **External demand**. Is the relevant end market expanding? For a steel maker, China property sales and fixed asset investment. For an exporter, US PMI and China PMI. Compare the last value with the value six and twelve prints earlier, and say the direction in points.
- **Input cost**. China PPI and Vietnam input price index (`gia_nvl`). Rising input prices help a producer only if it can pass them through, which Q6 tests.
- **Cost of capital**. US policy rate path. Rising global rates tighten valuation multiples for long duration cash flows.

Trap: an indicator titled with a country and a measure can be an index, a percent change, or a level. Read `unit` and `measure` before quoting. `ppi_nbs` is a percent change, `pmi_nbs` is a diffusion index where 50 is neutral, and `real_estate_nbs` is floor space sold in 100 million CNY.

Trap: a measure named `Chỉ số so với cùng kỳ năm trước` is a 100 based index. CPI at 103.14 is plus 3.14%, not plus 103%. The same applies to `iip` and retail sales.

## Q2. Vietnam macro and the industry

Data: `pack.macro.vn`, mapped from `icbCode[:4]` in `scripts/pack.py`. For banks: credit growth, interbank rate, system NPL, government bond yield. For steel: IIP, input price index, exports, Vietnam PMI. For retail: retail sales, CPI, employment.

Method: demand, cost, liquidity, same three channels. One paragraph per channel, each with the latest period and the direction.

Trap: `Dư nợ tín dụng` prints around 20,769,227 in the pack. The unit is billion VND, so about 20.8 quadrillion VND. Convert once, state the scale. A credit growth claim needs the year on year percent, which is a different series or a computed change, not this level.

Trap: quarterly series do not update monthly. `gia_nvl` at 2026Q3 is not evidence about 2026M11. Say the period.

## Q3. Position against the world

**FireAnt has no global peer data.** It has Vietnamese listings only. Do not turn a domestic comparison into a world ranking.

If a browsing tool is available, pull three to five global peers and record for each: name, market cap, P/E, EV/EBITDA, gross margin, ROE, and the source with a date. Store them under a `world_peers` heading in the report and label them `measured (external)`.

If browsing is not available, the answer is `Không đủ dữ liệu`, followed by the exact list of fields needed. That is a complete answer. A fabricated world ranking is not.

## Q4. Position against Vietnam

Data: `pack.scale`, `pack.peers`, `pack.indicators` (`value` against `industryValue`), `pack.industry`.

Compute and state separately:

- **Scale**: market cap, rank by market cap inside the ICB level 4 group, `peers_count`, `market_cap_share_of_peers_pct`, `revenue_share_of_icb_sector_pct`, `profit_share_of_icb_sector_pct`. HPG showing 49% of sector revenue and 94% of sector profit is a position claim the reader can check.
- **Returns**: ROE and ROA against the peer median in `pack.peers.median`.
- **Valuation**: P/E and P/B against the peer median and against `SectorPE` and `SectorPB` from `pack.derived.annual[-1].values`.

Trap: the peer list is ICB level 4 and the API may cap it. Call it a sample, not the whole industry, unless `peers_count` matches the named group.

Trap: a peer median P/E that includes negative earnings names is distorted. Say how many peers had a positive P/E, or exclude them and state the filter.

## Q5. A leading product in a defensible niche

**There is no product level data in this source.** You cannot verify "top 1" or "hard to replace" from FireAnt. You can assemble four proxies and say what they suggest.

1. **Pricing power**: gross margin level and `gross_margin_stdev_pct` over six years, and `derived.buffett.moat` which scores margin stability against the ICB sector. A stable margin above the sector through an input cost shock is evidence of pass through.
2. **Returns above the sector**: `ROIC`, `ROCE`, and ROE against `SectorROE` and the peer median, sustained for three years.
3. **Share**: `revenue_share_of_icb_sector_pct` and `profit_share_of_icb_sector_pct` above 30% in a group of many firms.
4. **Business description**: `profile_note` and `profile` for the products and channels the company names.

Verdict wording: `Có dấu hiệu lợi thế cạnh tranh` or `Không đủ dữ liệu để xác nhận vị trí top 1`. Then list the two facts that would settle it, for example segment revenue share from the annual report and customer concentration from the notes.

## Q6. Does growth require heavy fixed assets

Data: `derived.summary.capex_intensity_avg_pct`, `capex_to_depreciation_last`, `derived.annual[*].fixed_asset_ratio_pct`, `net_debt`, and the incremental test.

Incremental test over three years: change in parent profit divided by change in capex plus change in fixed assets. Low incremental profit per dong invested means growth is not converting.

Verdict: use `signals.capex.label`, which applies the same thresholds every time: `asset_light` under 5% of revenue, `moderate` to 10%, `asset_heavy` above. Translate to `Tài sản nhẹ`, `Trung bình`, `Cần đầu tư tài sản lớn` and quote the average intensity.

Trap: `InProgressLongTermAsset` and `FixedAsset` swap between years during a project. A falling fixed asset line with a rising construction line is not a sale of assets.

## Q7. Free cash flow positive and predictable

Data: `derived.annual[*].fcf`, `fcf_margin_pct`, `summary.fcf_years_positive`, `fcf_years_total`, `fcf_coefficient_of_variation`, `fcf_sign_changes`, `cash_conversion_5y`.

`signals.fcf.label` already applies the rule. Use it, then show the series.

- `stable_positive`: positive in at least four of the last five years and `fcf_coefficient_of_variation` under 1.0. Vietnamese verdict `Dòng tiền tự do dương và ổn định`.
- Positive but volatile, or three of five: `Dương nhưng khó dự đoán`.
- Negative in most years with capex above depreciation: `Âm do đầu tư`, and the question becomes whether the capacity under construction earns its cost of capital.

Trap: for a bank, operating cash flow moves with deposits and loans, so FCF is not the corporate concept. Say `không áp dụng theo cách hiểu thông thường` and use profit against provisions and equity instead.

## Q8. Dividends

Data: `pack.dividends`, `derived.annual[*].cash_dividend`, `stock_dividend`, `payout_ratio_pct`, `fa valuation` for `dividendYield` (a fraction, convert to percent).

Report the last five years as cash VND per share and stock dividend percent. Split cash from stock: a stock dividend dilutes and is not income.

Check consistency: cash every year, or gaps. A high payout with negative FCF is funded by debt or by the state, and needs a sentence.

## Q9. Is the leadership straight

**Integrity cannot be measured from this source.** Four proxies can be measured, and each one is a fact about behaviour, not about character.

1. **Promises kept**: `summary.plan_vs_actual`, `plan_years`, `plan_basis`, and both hit rates. The basis is `ambiguous` whenever neither the pre-tax nor the post-tax figure matches the published plan, and in that case the answer is unknown until the AGM resolution is read. The company publishes a profit plan at the AGM and the annual result either lands near it or does not. Consistent large misses, in either direction, are data. Use only when `plan_years` is at least three.
2. **Dilution against profit**: `share_count_change_pct` versus `profit_cagr_5y_pct`. Shares up 130% while five year profit CAGR is 3% describes where the value went. HPG and VCB both show large share growth; the interpretation differs by whether equity was raised at a fair price.
3. **Insider behaviour**: `pack.ownership.insiders` with `registeredVolume`, `executionVolume`, `startDate`, `endDate`. The direction code is undocumented, so report the volumes and dates and say the direction needs the filing. Registrations to sell that get executed before results are a flag.
4. **Cash returned versus raised**: cash dividends paid against any equity issuance in the same period, from `cash_dividend` and `share_count_change_pct`.

Verdict: `Không có dấu hiệu bất thường trong dữ liệu` or `Có điểm cần kiểm tra`, with the specific point. Never write that a person is honest or dishonest as a fact.

## Q10. Rates up: help or hurt

Data: `derived` for debt, interest and cash; `pack.macro.vn` for the SBV interbank rate and the government bond yield direction.

Classify the model first, then argue from the balance sheet.

- **Borrower**, non bank: `signals.rate_sensitivity.label` is `borrower`. Rates up is `Bất lợi`. Size it with `one_point_cost_pct_of_profit`, the profit hit from a one point rise applied to all short term interest bearing debt, and `interest_expense_pct_of_profit`. State the method, since it assumes repricing within a year.
- **Net cash**: `net_debt < 0` and treasury assets. Rates up is `Ủng hộ`, modestly.
- **Bank**: deposits reprice faster than loans in a tightening cycle, so NIM compresses first. Check `nim_pct` and `ldr_pct` over three years, and `cir_pct`. Verdict is usually `Bất lợi ngắn hạn, trung tính trung hạn`, and the evidence is the NIM path.
- **Real estate developer**: high leverage plus inventory funding. Rates up is `Bất lợi`, with the bond yield path as the leading indicator.

Trap: `TotalDebt` for a bank is mostly customer deposits. The pack sets `net_debt` to null for banks on purpose. Do not compute leverage for a bank from that field.

## Q11. Dong weaker: help or hurt

**The catalog has no USD/VND series.** The IMF exchange rate indicator has no Vietnam area, and no other source carries the rate. Do not quote a rate level. Reason from the company's own FX-sensitive lines and state the assumption ("VND down 5% against USD, other things equal").

Evidence available in the pack:

- **`EffectOfForeignExchangeDifference`** in the cash flow, summed in `summary.fx_effect_sum`. It is a revaluation item on cash, not the whole FX P&L, so it is a lower bound signal.
- **`FinancialExpense` minus `InterestExpense`**, in `summary.non_interest_financial_cost_sum`. This gap includes FX losses, derivatives and fees. A large gap that swings with the currency is a real exposure.
- **Business model**: export revenue share, imported input share, and foreign currency debt. The first two are not in the data, so they come from `profile_note` and the annual report, labelled as external.

Verdict: `Xuất khẩu ròng: tỷ giá tăng là lợi thế` or `Nhập khẩu ròng hoặc vay ngoại tệ: bất lợi`, with the magnitude from the two sums above.

## Closing the report

End with a risk register of five items, each dated and each tied to a pack number. Then the next three past events from `pack.events` that set expectations, and the estimated filing month for the next report. FireAnt returns no future dated corporate calendar, so do not claim a scheduled date you did not see. Finally list `data gaps`: every question answered `Không đủ dữ liệu`, with the exact field or source that would close it.

The report is finished when a reader can check every number and can see which conclusions rest on inference.
