# Sector rotation

**Goal.** Say which ICB industries are strong, whether the strength is recent or persistent, and which names carry it.

## Calls

```bash
fa sectors --stats --level 2 --change --sort change --desc
fa sector 8350 --history --from -90d --change        # industryCode from fa symbol
fa sector 8350 --rrg --from -90d
fa get /icb/3010/statistics                           # ICB scheme equivalent
fa get /icb/3010/symbols                              # constituents, ICB codes only
fa screen --sector 3010 --fields 'P/E,P/B,ROE' --sort ROE --desc
```

## Two code systems

`fa symbol VCB` returns `industryCode: "8350"` and `icbCode: "30101010"`. They feed different endpoints.

- `8350` style codes work with `/industries/*`: current stats, history, RRG, and `fa sector`.
- `3010` style codes work with `/icb/*`: constituent lists, industry statistics, industry financials, and `fa screen --sector`.

Do not pass one to the other. An empty array is the usual symptom.

## Steps

1. **Today.** Sort the 189 industry rows by `changePercent`. Keep the top and bottom five, with `totalValue` beside each so thin moves are visible.
2. **One month and three months.** For each candidate industry, `fa sector CODE --history` and compute the change from the first to the last close. Say the window. A sector up 3% on the day and down 8% on the month is a bounce, not a trend.
3. **Relative rotation.** `fa sector CODE --rrg` returns `rs` and `rm`. Compute quadrants yourself: `rs > 100 and rm > 100` is ahead of the market and improving, `rs > 100 and rm < 100` is ahead but fading, `rs < 100 and rm > 100` is improving from behind, `rs < 100 and rm < 100` is behind and getting worse. State the rule once.
4. **Breadth inside the industry.** `advancesValue` against `declinesValue` on the industry rows. A sector up on one large cap is a single name story.
5. **Constituents.** `fa get /icb/CODE/symbols`, then `fa screen --sector CODE` for the ratios. Name the two or three stocks that produced the move using `fa price` on them.
6. **Cross check with the macro.** Rates falling favours banks and real estate, a weak dong favours exporters, a commodity move shows up in the raw material industries. Pull the matching series with `fa macro series --search` before asserting the link.

## Checks

- Industry index levels are not VND. They are points with an arbitrary base. Only percentage changes are comparable across industries.
- `fa sector --history` returns ascending dates. `fa price` returns descending dates. Sort before you compute a return.
- An industry with three constituents and 20 billion VND of daily turnover is not a rotation candidate. Say the liquidity number.
- Turnover on the day of a big move is often the whole story. Compare with the 20 day average `totalValue` from the history series.

## Output

A table of the top three and bottom three industries: 1 day, 1 month change, turnover, quadrant. Then one paragraph per interesting industry naming the stocks that drive it and the macro series that supports or contradicts the move.
