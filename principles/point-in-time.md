# Point in time

Three dates separate a financial number from a lie about timing.

1. **Period end.** The quarter or year the figure describes.
2. **Publication date.** When the company released it. `fa events SYM --from -365d` gives you this: the `BCTC quý 3/2026` mark carries the date the filing landed.
3. **Fetch date.** `fetched_at` in the envelope.

Write the period. Write the fetch date. Add the publication date when the gap between period end and release matters, which it does for any "the market did not know this yet" claim.

## Comparing periods across companies

Latest available is not the same as same period. If company A has reported Q3 2026 and company B only Q1 2026, a table headed "Q3 2026" with both rows is wrong. Label each row with its own period, or compare the last common period.

## Prices

`fa price` returns rows newest first. Adjustments for splits and dividends change historical closes retroactively, so a return you computed last month may not match one computed today. State the window and the `adjRatio` if it is not 1.0 anywhere inside the window.

## Macro

Published macro data gets revised. `/macro-economic/series/{uid}/vintages` holds every publication of every period. A backtest that uses today's CPI for 2024 is not a backtest of what an investor knew in 2024.

For a current read, use `latest` and say `stage` and `loadedAt` from the block. For a historical claim, check whether a later vintage moved the number.

## Backtesting

Any rule you test must use, at each date, only data with `fetched_at` before that date. FireAnt does not store historical snapshots of most equity fields, so a clean backtest of a fundamental screen is not possible from this source alone. Say so instead of quietly using restated data.
