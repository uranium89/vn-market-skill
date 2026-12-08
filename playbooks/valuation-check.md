# Valuation check

**Goal.** Answer "is this cheap" with a peer comparison, a history, and an explicit statement of what the price already assumes.

## Calls

```bash
fa valuation <ticker>
fa indicators <ticker>
fa financials <ticker> --period Y --count 5 --fields PE,PB,PS,BasicEPS,BookValuePerShare,ROE,ROA,ParentCompanyShareholderProfitAfterTax,TotalStockHolderEquity,PlanningEPS
fa financials <ticker> --period Q --count 4 --fields BasicEPS,ParentCompanyShareholderProfitAfterTax
fa dividends <ticker>
fa price <ticker> --from -3y --vnd
```

## Steps

1. **Current multiple.** `fundamental.pe`, `eps`, `marketCap`, and the same three from `fa indicators` with `industryValue`. If the two disagree, one is stale. Use the dated one and say which.
2. **Peer set.** Prefer `industryValue` and `Sector*` fields, then a hand picked list from the same ICB level 4. Five to eight names. Show the median, not just the average.
3. **Own history.** P/E and P/B for five annual periods from `fa financials`. A multiple at the low end of its own range means something different from a multiple at the low end of the sector.
4. **What the price assumes.** Invert the multiple: earnings yield is `1 / P/E`. Compare it with the local risk free rate from `fa macro series --source sbv --search interest` or the government bond series, and with the sector. A 10x P/E on a 17% ROE bank and a 10x P/E on a 4% ROE manufacturer are not the same price.
5. **Earnings base.** Use `BasicEPS` from the latest annual, then check the trailing four quarters. A multiple on peak cycle earnings flatters the stock.
6. **Model prices.** `estimatedPrice` returns DCF, P/E, P/B and Graham variants. They are `null` for many tickers. If null, say the source has no model price. If present, quote the method, not just the number.
7. **Dividend support.** `fa dividends` for cash and stock history, `PayoutRatio`, `DividendYield` (converted from fraction). A high yield with a falling payout is a cut waiting to happen.

## The comparison that matters

Write the sentence a reader can argue with:

> At 9.96x earnings and 1.63x book, VCB is priced 37% above its industry's 7.27x and 41% above its 1.16x book, while earning a 17.5% ROE against the industry's 17.4%. The premium is not paid for returns.

## Checks

- A P/E can be low because the price fell or because earnings spiked. Check which.
- Negative earnings make P/E meaningless. Say so instead of printing a negative multiple.
- Cross holdings and minorities can make parent EPS the only honest per share number.
- Book value for a bank is only as good as the loan book behind it. Check `LoanlossReservesToNPL` and `NPLToLoan` before using P/B.

## Output

Current multiples with date, peer table with median, five year own history, the implied assumption in plain words, dividend support, and the one metric whose next print would change the call.
