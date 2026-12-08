# Output contract

The reader must be able to check every number you write and know when it was true.

## Shape of a claim

> VCB closed at 49,650 VND on 2026-12-07, down 0.3% from 49,800 the prior session (`fa price VCB --from 2026-12-01 --to 2026-12-07 --vnd`, fetched 2026-12-08).

Four parts, in this order: what, value with unit, as-of date, source call. Drop the source call only when the same paragraph already carries it.

## Labels

Put one label on each non-obvious statement.

- **measured**: printed by the API as is. "P/E is 9.96."
- **derived**: you computed it, show the inputs. "ROE of 17.5% against a 7.3x industry P/E implies the market pays less than the bank's own returns support."
- **inferred**: your reading of several measured facts. Say what would falsify it.
- **guess**: no data behind it. Mark it, or delete it.

Never present inferred as measured. The word "likely" is not a label.

## Units, every time

- Price: VND per share after `--vnd`, otherwise thousand VND. Say which.
- Market cap, revenue, profit, debt: VND. For scale, one of thousand billion VND (nghìn tỷ) or trillion VND, stated once per table.
- Ratios: percent when the field name says percent or the values sit between 0 and 100 for things like ROE, margins, NPL. Multiple for P/E, P/B, P/S.
- Index and sector index levels: points, not VND.
- Volume: shares.

## Tables

One row per period or per company, one column per metric, unit in the header, period in the first column. No totals column you did not compute. If a value is missing, write `n/a`, never `0`.

## Comparisons

State the base. "cheaper than the sector" needs the sector P/E and the date. "grew 20%" needs the base period. Two periods from different statements, or one TTM against one annual, is not a comparison.

## What never ships

- A price target without the method and the assumptions that drive it.
- A ranking that mixes banks and manufacturers on one ratio without a note.
- A number from memory. Rerun the command or remove the number.
- "The market expects" without a measurable proxy: price, volume, foreign flow, positioning, an event date.
- A recommendation that ignores liquidity. A 50 billion VND position in a name trading 2 billion VND a day is not executable.

## Closing a research answer

End with:

1. The three facts that drive the view, each dated.
2. The strongest fact against the view.
3. The next dated event or data release that could change it (`fa events`, `fa macro events`).
4. The commands to rerun when that lands.

A research answer that lists only supporting facts is unfinished.
