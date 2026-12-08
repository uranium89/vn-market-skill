# Data semantics

What each field means, verified against live responses. When in doubt, print one row and look.

## Prices and volume

`fa price` returns one row per trading day.

| Field | Meaning | Unit |
|---|---|---|
| `priceOpen` `priceHigh` `priceLow` `priceClose` | session prices | × `unit`, normally 1000, so thousand VND |
| `priceBasic` | reference price for the session, the prior close adjusted for corporate actions | same as close |
| `priceAverage` | volume weighted average price | same as close |
| `unit` | multiplier to VND. 1000 for stocks, 1.0 for indices | number |
| `totalVolume` | shares traded, including the put through and deal prints | shares |
| `dealVolume` `putthroughVolume` | negotiated and put through parts of `totalVolume` | shares |
| `totalValue` | turnover | VND |
| `buyForeignQuantity` `sellForeignQuantity` | foreign buys and sells | shares |
| `buyForeignValue` `sellForeignValue` | foreign turnover | VND |
| `currentForeignRoom` | shares still available to foreign buyers | shares |
| `adjRatio` | adjustment factor carried by the API | number |
| `propTradingNetValue` | proprietary net value | VND |

Check units with a real row before publishing: for a stock, `priceClose × unit` must land near `fundamental.low52Week` to `high52Week`.

Indices are symbols too: `VNINDEX`, `HNXINDEX`, `VN30`, `HNX30`. `fa symbol VNINDEX` returns `type: "index"` and `fa price VNINDEX` returns points with `unit: 1.0`. `UPCOM` and the wider VN100, VNMID, VNSML families are not available as symbols. Index futures such as `VN30F1M` return `type: "futures"`.

Do not compute a return from two closes across an ex-dividend or split date without checking `adjRatio` and `fa events` for that window. If the ratio changed mid window, say so instead of publishing a return.

## Fundamentals (`fa valuation`, `fa financials`)

- `sharesOutstanding`, `freeShares`: shares.
- `marketCap`: VND. Divide by `sharesOutstanding` and compare with the close to confirm units.
- `low52Week`, `high52Week`: VND.
- `pe`, `eps`: multiple and VND per share.
- `dividend`: VND per share, cash, trailing.
- `dividendYield`, `foreignOwnership`, `institutionOwnership`, `insiderOwnership`: fractions, not percent. 0.196 means 19.6%.
- `sales_TTM`, `netProfit_TTM`: VND, trailing twelve months.

During a trading session the quote moves and `fundamental` does not. `marketCap`, `pe` and `eps` reflect the last completed session, so a live price divided into market cap can drift by the day's move. Use the quote date and the fetch time, and do not present an intraday multiple as live.

`fa financials SYM` returns one object per period, each with a `financialValues` map of roughly 300 fields. Groups that matter:

- Income: `TotalRevenue`, `NetSale`, `GrossProfit`, `OperatingProfit`, `ProfitBeforeTax`, `ProfitAfterTax`, `ParentCompanyShareholderProfitAfterTax`.
- Balance: `TotalAsset`, `TotalDebt`, `StockHolderEquity` or `TotalStockHolderEquity`, `Cash`, `TotalInventory`, `TotalCurrentAsset`.
- Cash flow: `CashflowFromOperatingActivity`, `CAPEX`, `FCF`, `DepreciationAndAmortization`.
- Ratios: `PE`, `PB`, `PS`, `EVOverEBITDA`, `ROE`, `ROA`, `ROCE`, `ROIC`, `GrossMargin`, `OperatingMargin`, `ROS`, `CurrentRatio`, `InterestCoverageRatio`, `TotalDebtOverEquity`.
- Growth: `ProfitGrowth`, `SaleGrowth`, `TotalAssetGrowth`, `EquityGrowth`, each with `_TTM`, `_LFY`, `_03Yr`, and some `_MRQ`, `_YoY`, `_QoQ` variants.
- Relative: every `Sector*` field, the same metric for the ICB industry.
- Quality: `PiotroskiFScore`, `ManufacturingZScore` or `NonManufacturingZScore`, `ROAScore`, `CFOScore`, `AccrualScore`.
- Forward: `PlanningRevenue`, `PlanningProfitAfterTax`, `PlanningEPS`. These are company plans, not forecasts. Say "company plan".
- Corporate actions: `CashDividend`, `StockDividend`, `PayoutRatio`.

Suffixes are not decoration. `_TTM` is trailing twelve months, `_CUM` is cumulative from the fiscal year start, and a bare field is the period in the row. Comparing `ProfitAfterTax` of a half year against a full year understates growth by half.

`CompanyType` is `General` or `Bank`. Banks expose `InterestAndSimilarIncome`, `NetInterestIncome`, `TotalOperatingIncome`, `CreditRiskProvisionsExpense`, `CustomerLoan`, `DepositOfCustomer`, `NIM`, `CIR`, `LDR`, `LAR`, `NPLToLoan`, `CAR`, and no `GrossProfit` meaning. Manufacturers expose nothing of the bank set. Never rank the two together on one ratio without a note.

`fa statement` returns only the headline lines: balance sheet `Asset`, `Liability`, `Equity`; income statement `Sales`, `GrossProfit`, `OperatingProfit`, `NetProfit`, `NetProfit_PCSH`. Use it for a quick sanity number, use `fa financials` for anything else.

`fa indicators` returns 20 ratios with `value`, `industryValue`, and `change`. `change` is the move against the prior period in percent. Treat it as an inference until a second call confirms the base period.

## Ownership

- `fa holders`: major shareholders with `shares` and `ownership` (a fraction, not percent), plus `isOrganization`, `isForeigner`, `isFounder`.
- `fa insiders`: registered and executed transactions with `registeredVolume`, `executionVolume`, `startDate`, `endDate`, and a numeric `type`. The direction code is not documented; do not label a row buy or sell from `type` alone. Cross check with the holder's position change or `/symbols/transactions/{transactionID}`.
- `fa officers`: board and management with positions.
- `fa subsidiaries`: stakes in other listed companies.
- `fa events`: the timeline. `label` `F` is a financial filing, `D` a dividend, plus AGM and listing marks. Titles already embed the reported number, for example `BCTC quý 3/2026|LN: 9.033,3 tỷ, +0,1% (vs. Q3/25)`.

## Industries

Two trees, do not mix them.

- `/industries` has 4 levels with a `level` field per row and 189 stat rows in `current-stats`.
- `/icb/statistics` uses 2, 4, 6, and 8 digit codes, where 2 digits is level 1.

`fa sectors` handles both. `fa sectors --stats` with no level returns all 189 industry rows. `--level 1` switches to the ICB set. `--level 2` joins the tree and keeps level 2 industries.

`fa sector CODE --rrg` returns `rs` and `rm` per day. 100 is the market neutral line. Compute the quadrant yourself and state the rule you used, for example: `rs > 100 and rm > 100` improving, `rs > 100 and rm < 100` fading.

## Macro

`fa macro sources` lists 28 sources: `nso` (statistics office), `sbv` (central bank), `customs`, `imf`, `imf_weo`, `worldbank`, `pmi`, `gold`, `bank_rates`, `treasury`, `vsdc`, `fia`, `province_stats`, and others.

`fa macro series` returns metadata plus a `latest` block: `period`, `value`, `unitName`, `status`, `stage`, `loadedAt`, `previousPeriod`, `previousValue`, `change`. A series is identified by `uid`, not by indicator alone, because one indicator has many items, measures, and areas.

Frequency codes: `A` annual, `MY` multi year, `H` semi annual, `Q` quarterly, `M` monthly, `SM` semi monthly, `D` daily.

Old values get revised. `/macro-economic/series/{uid}/vintages` returns every publication of a period, and `/derived` returns owner computed year on year and period on period changes. Use `vintages` before claiming a historical number was known at the time.

`fa macro events` returns dated macro events with `scope` (global, vietnam), `exposure` (high, medium, low), impact score, channels, and source links. This is the calendar for "what could change the view".

## Market structure, not from the API

Daily price limits are ±7% on HSX, ±10% on HNX, ±15% on UPCOM. Tick sizes on HSX step with the price band. These rules are stable but they are not in the payload, so a limit up or limit down move has to be inferred from the high equalling the low and the reference price, and labelled as inferred.
