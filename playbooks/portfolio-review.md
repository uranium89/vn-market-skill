# Portfolio review

**Goal.** Value a list of holdings, show concentration and risk, and put every position next to the dated event that will change its story.

## Input

A CSV with a header row. `cost` is optional, in VND per share.

```csv
symbol,quantity,cost
VCB,1000,52000
FPT,500,100000
HPG,2000,25000
```

## Calls

```bash
fa portfolio positions.csv
fa portfolio positions.csv --select symbol,quantity,value_vnd,weightPercent,pnlPercent
fa valuation <largest ticker>
fa events <ticker> --from -90d --to 120d
fa macro events --from today --to 30d --scope vietnam --exposure high
fa price <ticker> --from -1y --change
```

## Steps

1. **Value it.** `fa portfolio` returns `price_vnd` from the last close, `value_vnd`, `weightPercent`, and `pnlPercent` against your cost. `missing_prices` names anything the API could not price. A ticker with no price is usually delisted, merged, or misspelled.
2. **Concentration.** Sum the top three weights. Over 50% in three names is a position in one idea, whatever the sector labels say. Group by `fa symbol` industryCode to see the real exposure.
3. **Liquidity.** For each holding above 10% weight, `fa price` for 20 sessions and take the median `totalValue`. Days to exit is position value divided by that median. Over five days at 20% of volume, the position is too big for the market.
4. **Risk per name.** `fa valuation` for multiples, `fa financials` for leverage and coverage, `fa indicators` for the quality scores. One line per holding, no more.
5. **Calendar.** `fa events` per holding for the next quarter, then `fa macro events` for the market. Build one dated list, because three filings in the same week is a portfolio level event.
6. **What would you sell.** For each holding, name the metric that has deteriorated since purchase, or state that nothing has.

## Checks

- Weights come from market value, not cost. A winner that doubled is a bigger weight than its purchase size suggests.
- `pnlPercent` ignores dividends and fees. `fa dividends` has the cash per share; add it explicitly if the reader cares about total return.
- A position at a limit up or limit down price is not liquid at that price. Check `priceHigh == priceLow` on the last session.
- Foreign room can block a buyer but not a seller. It matters for size and timing, not for exit.
- Fractions from the API, percentages in the answer. `foreignOwnership: 0.196` is 19.6%.

## Output

A table: ticker, quantity, value, weight, P&L, next event. Then three observations: concentration, liquidity, and the single most dated risk. Then the holdings with no upcoming catalyst, because those are where a stale thesis hides.
