# Unit discipline

Most wrong answers in this dataset are a scale error, not a reasoning error. One price is in thousand VND, the market cap beside it is in VND, and a ratio sitting next to both is percent.

## The three scales

| What | Raw from the API | How it prints |
|---|---|---|
| Quote prices | thousand VND (`unit: 1000`) | 49.65 means 49,650 VND |
| Index levels | points (`unit: 1.0`) | 1657.8 points, no currency |
| Market cap, revenue, profit, debt, turnover | VND | 414,859,268,417,100 VND |
| `fundamental.low52Week`, `high52Week`, `dividend` | VND | 48,950 VND |
| `foreignOwnership`, `dividendYield`, `ownership` | fraction | 0.196 means 19.6% |
| ROE, margins, NPL, growth fields | percent | 17.48 means 17.48% |
| P/E, P/B, P/S | multiple | 9.96x |

## Convert once

Do arithmetic in the raw units the API gave you, then convert at the moment you write the sentence. Converting mid calculation is how a 1,000x error gets into a chart.

## Two checks before you publish

1. `fundamental.marketCap / fundamental.sharesOutstanding` must land within a few percent of the close, once you apply `unit`. For VCB: 414.86 trillion / 8.356 billion shares = 49,650 VND, and the 2026-12-07 close was 49,650 VND. If your ratio is off by 1,000, you have the scale wrong.
2. `totalValue / totalVolume` must land near `priceAverage` times `unit`. For VCB on 2026-12-07: 171.97 billion / 3.446 million shares = 49,908 VND, and `priceAverage` was 49.94.

## Presenting scale

Vietnamese readers use nghìn tỷ, which is a thousand billion, or 10^12. English readers use trillion and billion. Pick one per document, state it once, and stay consistent. "1.2 quadrillion VND" is a unit error in prose even when the number is exact.

## Volume

Volume is shares, not lots. The exchange trades in lots of 100 for most orders, but the API reports shares. Do not divide by 100 to "fix" it.
