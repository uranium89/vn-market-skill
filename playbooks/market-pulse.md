# Market pulse

**Goal.** One screen of what the Vietnamese market did, with numbers that can be checked, in under ten calls.

## Calls

```bash
fa price VNINDEX --from -10d --change
fa price HNXINDEX --from -10d --change
fa movers --top actives --count 15
fa movers --top gainers --count 15
fa movers --top losers --count 15
fa contributors --index VNINDEX
fa sectors --stats --level 2 --change --sort change --desc
fa macro events --from today --to today --limit 20
fa reports --from today --limit 10
```

Add `fa price VNINDEX --from -1y --change` only when the reader needs the trend, not the day.

## Steps

1. **Index.** Last close, `changePercent`, turnover `totalValue`, and the 20 session range from `priceHigh` and `priceLow`. Rows come newest first.
2. **Breadth.** Count how many of the top 15 actives closed up versus down using `fa price` on those tickers, or use the gainers and losers lists as a directional read and say it is a list, not a count. Do not claim "70% of the market rose" from a top 15 list.
3. **Drivers.** `contributors` gives index points per name. The top three explain the move more often than the sector table does.
4. **Sectors.** Sort by `changePercent`. Report the top and bottom three with turnover, so a 0.9% move on 20 billion VND does not read the same as on 2 trillion.
5. **Foreign and proprietary flow.** No market wide aggregate is exposed. Use `fa price` on the ten largest contributors and sum `buyForeignValue - sellForeignValue`. Label it "ten largest contributors", never "the market".
6. **Calendar.** Today's `macro events` and `reports` give the scheduled context. If nothing is listed, say the calendar is empty, not that nothing happened.

## Checks

- `priceClose × unit` for a stock must be within its 52 week range. An index row has `unit: 1.0`; a VND conversion there is a unit error.
- A sector move with turnover under 50 billion VND is noise. Say so.
- `advancesValue` and `declinesValue` on the sector rows are value based, so a large cap can flip the sign. Use them as a proxy and label it.

## Output

A short table: index level and change, turnover, breadth proxy, top three contributors, top and bottom three sectors with turnover, next scheduled event. Then two sentences on what the data does and does not support. No forecast from one session.
