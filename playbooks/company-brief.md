# Company brief

**Goal.** A defensible one page on a listed Vietnamese company: what it earns, what it costs, who owns it, what can go wrong, what happens next.

## Calls

```bash
fa search <name>                     # confirm the ticker before anything else
fa symbol <ticker>
fa valuation <ticker>
fa price <ticker> --from -1y --vnd --change
fa financials <ticker> --period Y --count 5 --fields TotalRevenue,NetSale,GrossProfit,ProfitAfterTax,ParentCompanyShareholderProfitAfterTax,TotalAsset,TotalDebt,StockHolderEquity,CashflowFromOperatingActivity,ROE,ROA,TotalDebtOverEquity,InterestCoverageRatio
fa financials <ticker> --period Q --count 4 --fields TotalRevenue,ProfitAfterTax,ParentCompanyShareholderProfitAfterTax
fa indicators <ticker>
fa holders <ticker>
fa insiders <ticker> --limit 20
fa events <ticker> --from -365d
fa news <ticker> --limit 10
fa dividends <ticker>
```

Add `fa statement <ticker> --statement BS` when the balance sheet shape matters and `fa financials` output is too wide.

## Steps

1. **Identity.** Ticker, exchange, `type`, `icbCode`, current price with date. Confirm the name matches what the user asked for. Two companies can share a short name.
2. **Scale.** Market cap, shares outstanding, 52 week range, beta, `dividendYield` and `foreignOwnership` as fractions converted to percent.
3. **Earnings.** Five annual periods: revenue, gross profit, net profit, parent net profit. Then four quarters for the recent trajectory. Check `CompanyType` first: for a bank swap in `TotalOperatingIncome`, `NetInterestIncome`, `NIM`, `CIR`, `NPLToLoan`.
4. **Quality.** Operating cash flow against net profit for each period. `PiotroskiFScore`, `AccrualScore`. Rising profit with weak operating cash is the single most common red flag in this dataset.
5. **Balance sheet.** Debt, equity, interest coverage, and for a bank the loan book, deposits, and provisions.
6. **Valuation.** P/E, P/B, P/S against `industryValue` from `fa indicators` and against `Sector*` fields. Say which base you used.
7. **Ownership.** Major holders with `ownership` as percent, foreign ownership, recent insider registrations. Note intent to sell as intent, not as a sale, until `executionVolume` is filled.
8. **Calendar.** Next filing date and dividend marks from `fa events`. Filings cluster around the end of January, April, July, and October.
9. **Risk.** Name the two facts from steps 3 to 7 that could break the story.

## Checks

- Parent net profit, not total, for per share work.
- A bank's `TotalDebtOverEquity` is not comparable to a manufacturer's.
- `estimatedPrice` fields are `null` for most tickers. If they are null, say the API has no model price, and do not invent one.
- One year of price history is enough for context, not for a return claim. State the window when you quote a return.

## Output

Identity and scale, five year earnings table, four quarter trend, quality check, valuation against peers, ownership, dated calendar, two risks, and the evidence labels from `principles/claim-labels.md`.
