# Screen for ideas

**Goal.** Turn a vague idea into a shortlist of named companies, each with a reason and a test that could kill it.

## Calls

```bash
fa screen --exchange HSX --tradeable --where 'P/E>0,P/E<20' --sort ROE --desc --limit 30
fa screen --exchange HSX --where 'P/B<1,ROE>12,TotalDebtOverEquity<1' --sort 'P/B' --limit 30
fa screen --symbols <the shortlist> --fields 'P/E,P/B,ROE,ROA,EPS'
fa financials <ticker> --period Y --count 4 --fields TotalRevenue,ProfitAfterTax,ROE,TotalDebtOverEquity,CashflowFromOperatingActivity
fa price <ticker> --from -6m --change
fa events <ticker> --from -180d
```

`fa screen` pulls 20 ratios per symbol. The available columns are whatever `fa indicators` returns for that ticker: `P/E`, `P/S`, `P/B`, `EPS`, `%Lãi ròng`, `YOEA`, `NIM`, `COF`, `LAR`, `LDR`, `CLR`, `CTA`, `ELR`, `ROA`, `ROE`, `CIR`, `LLRL`, `LLRNPL`, `%Nợ xấu`, `PCL`.

A full HSX screen is 438 symbols and takes about 30 seconds cold, then caches for 12 hours. HNX is 299, UPCOM 804.

## Steps

1. **Write the thesis as a filter before you run it.** "Cheap and profitable" is `P/E<15,ROE>15`. "Asset backed" is `P/B<1`. A screen run first and rationalised later is a random number generator.
2. **Fix the universe.** One exchange, or an explicit list from `fa symbol` ICB codes. Do not mix an HSX screen with UPCOM names and call it one comparison.
3. **Run it, then shrink it.** Sort by the metric that matters for the thesis, keep 20 to 30, and write down why each one is on the list.
4. **Verify the survivors.** On the shortlist run `fa indicators` and `fa financials`. Screens pick up one off gains, restatements, and shell companies. Check `PiotroskiFScore`, operating cash flow, and whether the profit is from operations or from a one time item.
5. **Check the trap.** High ROE with `TotalDebtOverEquity` above 2 is leverage, not quality. Low P/B with a rising `%Nợ xấu` or a falling `GrossMargin` is cheap for a reason.
6. **Check liquidity.** `totalValue` on the last 20 sessions. Under 1 billion VND a day, the name cannot absorb real size. Say it.
7. **Pick three to five.** For each: the measured fact that puts it on the list, the reason it might be cheap, the falsifier, the dated event that resolves it.

## Checks

- Banks and manufacturers need separate screens. `NetSale` based fields are meaningless for a bank.
- A `P/E` from `financial-indicators` uses the last reported period. Around filing season, half the market is stale by one quarter. Note the date.
- `--tradeable` drops names with no P/E, which removes loss makers and some illiquid listings. Mention which you dropped.
- Duplicated exposure is not diversification. Three steel names and two banks is two bets.

## Output

The filter you ran, verbatim. Universe size, screened count, matched count. A table of the shortlist with the ratio that got them in. For each finalist, one paragraph: measured reason, inferred reason for the discount, falsifier, next dated event.
