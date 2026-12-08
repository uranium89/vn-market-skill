# Buffett and Munger tests

The report can be run through the criteria Buffett and Munger describe publicly. What this file does is translate each idea into something FireAnt can measure, name the threshold, and say what the data cannot settle.

`scripts/pack.py` is authoritative for the thresholds. `derived.buffett` carries every test with its value and the threshold it was checked against, plus a `score` that counts how many tests were computable.

A pass is a necessary condition, not a buy signal. A company can pass all of them and still be a bad investment at the wrong price, and can fail one for a reason the data does not show.

## 1. Circle of competence, and the too hard pile

Munger's version is that you must be able to state why the business will still be earning money in ten years. Buffett's is that you draw a circle around what you understand and stay inside it.

The data cannot measure understanding. The skill forces the question instead: write three sentences on how the company makes money and what would stop it. If you cannot, the answer is `too hard`, and the report stops there.

A `too hard` verdict is a successful use of the skill.

## 2. Durable moat

A moat is a structural reason competitors cannot copy the returns.

Four tests, one point each, from `derived.buffett.moat`:

| Point | Test | Threshold |
|---|---|---|
| 1 | median ROIC | at or above 15% |
| 2 | median ROE | at or above 15% |
| 3 | gross margin above the ICB sector | in most years |
| 4 | gross margin stability | standard deviation at or below 3 points |

Three or four points is `durable`, two is `narrow`, one or none is `none`.

Why these four. Returns above the cost of capital are the outcome a moat produces. A margin above the sector, held through input cost swings, is what pricing power looks like in the accounts. A margin that jumps around is a commodity.

Limits. Six years is short and one cycle can hide a moat or invent one. ROIC is a vendor calculation with its own definition of invested capital. A bank has no ROIC in this dataset, so the test falls back to ROE and the sector comparison.

## 3. Owner earnings

Buffett's owner earnings are reported profit plus non-cash charges, minus the capital spending needed to keep the business running at its current volume, minus working capital needs.

The dataset does not separate maintenance capex from growth capex, and the working capital field does not state its sign. So the skill uses the cash version:

```
owner earnings = operating cash flow − min(capex, depreciation)
```

Operating cash flow already contains the working capital movement and the non-cash charges, so only the maintenance capex question is left. `min(capex, depreciation)` treats a company that spends less than depreciation as spending all of it on maintenance.

For HPG 2025: cash flow from operations 17,366 billion, depreciation 8,471 billion, capex 25,680 billion. Owner earnings 8,895 billion, not the reported profit of 15,453 billion. The difference is the expansion.

The test is that the three year average is positive.

## 4. The one dollar test

Buffett's owner principle is that every dollar of earnings retained must create at least a dollar of market value. Otherwise the company should pay it out.

```
retained = sum of parent profit − cash dividends paid
value created = market cap at the end of the window − market cap at the start
ratio = value created / retained
```

Pass at 1.0x or better. `derived.buffett.one_dollar_test` carries the window, both amounts, and the ratio.

HPG, 2020 to 2025, fails at 0.78x: 83.9 trillion VND retained, 65.3 trillion of market value created. FPT passes at 5.21x.

The test answers the capital allocation question that share count alone cannot. It is also immune to bonus shares, because the market price adjusts when the share count changes.

Limits. Market value moves with the whole market, so a five year window can flatter or punish a good operator. Use the ratio as evidence, not as proof, and say the window.

## 5. Predictability

If you cannot forecast the earnings, you cannot value the business.

Four components, one point each, from `derived.buffett.predictability`:

- revenue coefficient of variation at or below 0.25
- profit coefficient of variation at or below 0.4
- gross margin standard deviation at or below 3 points
- free cash flow changed sign at most once

Three or four points is `predictable`, two is `mixed`, one or none is `unpredictable`.

Limits. A commodity producer can look stable through one cycle. Six years of annual data is not a business cycle. Read the `caveat` field before writing "predictable".

## 6. Never risk what you need

Buffett's rule is to survive first. Two thresholds:

- net debt below 2x equity
- interest cover at or above 3x

For a bank the test changes: equity to assets at or above 6% and NPL below 3%. Deposits are not borrowings, so `pack.py` sets bank net debt to null on purpose.

## 7. Management: capital allocation and candour

Three measurable behaviours, none of them a character judgement.

**Promises.** The profit plan published at the AGM against the result. The trap is basis: some companies publish a pre-tax plan, some post-tax, and the field does not say which. The pack computes a median plan-to-actual ratio on both bases and only claims a basis when one is within 5% of 1.0. Otherwise the basis is `ambiguous`, the hit rate is shown for both, and the test is marked `unknown`. Read the AGM resolution before scoring this.

**Dividends.** Cash paid every year, or not. `signals.dividends` labels `regular_cash`, `irregular_cash`, `stock_only`, or `none`. A stock dividend is not income.

**Share growth.** `signals.dilution` reports the share count change, the growth implied by the declared stock dividends, and the difference. Bonus shares move the count without moving value. Growth beyond the bonus estimate is a cash issue or an employee scheme, and whether it was dilutive depends on the issue price, which this source does not carry. Do not call it dilution without the price.

What cannot be measured here: candour in disclosure, related party dealings, the quality of an acquisition, whether the board resists the institutional imperative. Say so, and name the document that would answer it.

## 8. Margin of safety

Price against a conservative value, not a precise one.

```
owner earnings yield = average 3y owner earnings / market cap
spread = yield − 10 year government bond yield
no growth value = average 3y owner earnings / required return
```

`--required-return` sets the discount rate, default 0.12. The pack needs the bond yield, so it resolves the HNX ten year benchmark itself and records the series in `derived.buffett.bond_source`.

The `no_growth_value` is a floor under a no-growth assumption. It treats all capex above depreciation as discretionary, which punishes a company that is building capacity that will earn a return. Say that when quoting the number, and do not present it as intrinsic value.

The spread test is the simpler one and harder to misuse: owner earnings yield above the ten year bond means the business earns more on its enterprise value than the government pays on its debt.

## 9. Invert, always invert

Munger's instruction is to ask how this fails before asking how it wins.

`derived.buffett.red_flags` lists the ways the data shows a company losing money:

- free cash flow negative in three or more years
- interest cover below 3x
- net debt above twice equity
- capital intensive and earning below 10% on capital
- gross margin down three years running
- profit plan missed in most years, when the basis is clear
- revenue swings too wide for a ten year forecast
- free cash flow changed sign three or more times

Zero or one flag is `clean`, two or three is `watch`, four or more is `avoid`. The report must still explain each flag, because a cyclical at the bottom of a cycle produces several at once and that can be the opportunity.

## 10. Concentration and horizon

These are portfolio decisions, not company ones, and they live in `playbooks/portfolio-review.md`. A punch card of ten positions means each one must clear the bar above. Twenty five positions means none of them got real attention.

The horizon assumption matters for every number in this file. Owner earnings, moat, and the one dollar test are ten year questions. A twelve month chart is not evidence for any of them.

## Where the method does not transfer

Stated plainly so the report does not pretend.

- **Scale and liquidity.** Buffett's universe trades tens of millions of dollars an hour. Many Vietnamese names trade under one billion VND a day. A position you cannot exit is not the same investment, whatever the multiple.
- **Governance vintage.** State ownership, family conglomerates, and cross holdings change what a minority shareholder controls. `fa holders` shows the concentration. Whether it protects or traps you is a judgement.
- **Disclosure.** Segment profit, maintenance capex, and issue prices are not in this API. Several tests above are proxies for exactly those disclosures.
- **Bonus share culture.** Share counts in Vietnam move for reasons that have nothing to do with dilution. The pack reports the facts and refuses the verdict.
- **Not advice.** These are filters for research. They do not tell anyone what to buy, and the skill does not produce price targets.
