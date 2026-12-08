---
name: vn-market
version: 1.4.0
description: Vietnam market data and equity research through the FireAnt API. Use when a task needs Vietnamese stock prices, financials, valuation ratios, shareholder structure, sector rotation, foreign flows, or Vietnam macro series (CPI, GDP, rates, PMI, credit, trade). Triggers on tickers like VCB, HPG, FPT, VNM, on VNINDEX or HNX/UPCOM, and on questions about the Vietnamese market, a listed company, or Vietnam macro. Also use for screening the 1,500 listed tickers, for the eleven question company report, for the HTML chart report, for value investing checks on moat, owner earnings, the one dollar retained test, margin of safety, and inversion, and for Vietnamese requests such as bao cao doanh nghiep, bao cao bieu do, phan tich co phieu, vi mo Viet Nam, lai suat, ty gia, co tuc, dinh gia, loi the canh tranh, gia tri noi tai.
---

# vn-market

Data first. Every number you report must come from `scripts/fa.py` in this session, with the date it was true.

## The one rule

If a number was not printed by a command you ran, you do not know it. Run the command or say what is missing. Never fill a gap from memory, from a prior chat, or from general knowledge about "the Vietnamese market".

## Setup

`scripts/fa.py` needs Python 3.8+ and nothing else. First call authenticates anonymously and caches the token in `~/.cache/vn-market`.

Paths below are relative to the directory that holds this `SKILL.md`. Run commands from there, or prefix the script with that directory. A working directory somewhere else is the usual reason a command appears missing.

```bash
python3 scripts/fa.py auth
python3 scripts/fa.py search vietcombank
python3 scripts/fa.py price VCB --from 2026-11-01 --to 2026-12-08 --vnd
```

Every command prints one JSON envelope:

```json
{"source": "fireant", "endpoints": ["/symbols/VCB/historical-quotes"], "fetched_at": "2026-12-08T08:15:00+07:00", "units": {...}, "count": 24, "data": [...]}
```

Cite the endpoint and `fetched_at` when a number matters. `--select a,b,c` trims rows, `--pretty` indents, `--max-age 300` reuses a recent response.

## Route the task

| Question | Playbook |
|---|---|
| What happened in the market today | `playbooks/market-pulse.md` |
| Tell me about one company | `playbooks/company-brief.md` |
| Full company report on the eleven fixed questions | `playbooks/company-report.md` |
| Does this pass a Buffett and Munger style filter | `playbooks/buffett-lens.md` |
| Find me ideas / screen the market | `playbooks/screen-for-ideas.md` |
| Is this cheap, and is the market wrong | `playbooks/valuation-check.md` |
| Which sectors are working | `playbooks/sector-rotation.md` |
| Vietnam macro, rates, inflation, trade | `playbooks/macro-brief.md` |
| Review these holdings | `playbooks/portfolio-review.md` |

Read the playbook before you call commands. Each one names the calls, the order, and the checks that stop a wrong answer.

## Required reading by task

- A full company report: `references/report-template.md`, `references/industry-macro-map.md`, and `references/vietnamese-terms.md` for the wording
- A value investing filter: `references/buffett-munger-checklist.md`
- Any output with numbers: `references/output-contract.md`
- Units, periods, adjusted prices, ICB levels: `references/data-semantics.md`
- Field names for financials: `references/field-map.md`
- Endpoint parameters, 404 traps, raw passthrough: `references/fireant-api.md`

## Principles

Each file is short and changes a decision. Read the one that matches the call you are about to make.

- `principles/evidence-or-silence.md` before writing any number.
- `principles/point-in-time.md` before comparing periods or backtesting.
- `principles/unit-discipline.md` before mixing a price, a market cap, and a ratio.
- `principles/like-for-like.md` before ranking companies against each other.
- `principles/claim-labels.md` before writing a conclusion.
- `principles/downside-first.md` before recommending anything.

## Commands

Market and price

```bash
fa price VCB --from -90d --to today --vnd --change   # OHLCV, prices in VND, percent moves
fa movers --top gainers --exchange HSX --count 15     # tickers only, price them yourself
fa contributors --index VNINDEX                       # who moved the index, in points
fa sectors --stats --level 2                          # ICB industries, index stats
fa sector 8350 --rrg --from -90d                      # relative rotation series
```

Company

```bash
fa symbol VCB                                        # exchange, type, ICB code
fa valuation VCB                                     # market cap, 52w, model prices
fa financials VCB --period Y --count 5 --fields TotalRevenue,ProfitAfterTax,ROE
fa statement VCB --statement IS --period Q --count 4  # headline lines only
fa indicators VCB --group "định giá"                 # 20 ratios with industry average
fa holders VCB ; fa insiders VCB ; fa officers VCB ; fa subsidiaries VCB
fa events VCB --from -365d                           # filings, dividends, AGM
fa news VCB --limit 10                               # community and news posts
```

Full report pack, one call per company

```bash
python3 scripts/pack.py HPG --out /tmp/HPG.json   # ~20s, every series the report needs
python3 scripts/pack.py VCB --out /tmp/VCB.json --full
python3 scripts/pack.py HPG --refresh --out /tmp/HPG.json   # after a filing, bypass the cache
```

Then render the visual report:

```bash
python3 scripts/report.py /tmp/HPG.json --out HPG.html
```

One self contained HTML file with SVG charts, no network and no JavaScript. It carries the price and turnover, revenue and profit against margins, free cash flow against owner earnings, a peer valuation map, the industry index, the Buffett test table with red flags, the macro series, ownership, dividends, events, and the data appendix.

`derived.buffett` holds the moat, owner earnings, one dollar retained, predictability, red flag and margin of safety tests, each with its threshold. `--required-return` sets the discount rate for the no growth bound, default 0.12.

Then read `derived.signals` first. It holds the rule based labels for free cash flow, capex profile, dividends, balance sheet, dilution, kept promises, rate shock, and FX drag, each with the numbers behind it. Start from the label, then explain it.

Cross-section and macro

```bash
fa screen --exchange HSX --where 'P/E>0,P/E<20,ROE>15' --sort ROE --desc --limit 20
fa screen --symbols VCB,FPT,HPG --fields 'P/E,P/B,ROE'
fa macro sources ; fa macro indicators --source nso --search cpi
fa macro series --source nso --indicator cpi --frequency M --limit 5
fa macro data --uid <uid from series> --from -24m
fa macro events --from -90d --scope vietnam --exposure high
fa reports --from -30d --symbol VCB
```

Anything else in the API:

```bash
fa get /symbols/VCB/financial-data-by-period --query year=2025 --query quarter=0
```

## Traps that produce wrong answers

- Quote prices are thousand VND. `priceClose: 49.65` means 49,650 VND. Add `--vnd`, or read `units` in the envelope.
- `fundamental.marketCap` and `low52Week` are already VND. Do not scale them again.
- `movers` returns tickers with no percentage. Price each one before claiming a size.
- A bank has a different field set from a manufacturer. `NetSale` is not revenue for a bank; use `TotalOperatingIncome` and `NIM`.
- `NetProfit` includes minorities. `ParentCompanyShareholderProfitAfterTax` is the number attributable to shareholders.
- Sector statistics come back empty for some codes. An empty array is a data gap, not a zero.
- `--from -30d` needs the glue in the CLI; write `--from=-30d` if your shell strips it.
- Two ratio conventions. `financial-indicators` returns percent (ROE 17.48). `financial-data` returns fractions (ROE 0.1672). `pack.py` converts the fraction fields and also computes ROE and ROA from profit and average equity, so use `derived`.
- `pack.py` sets `net_debt` to null for banks, because customer deposits are not borrowings. Do not compute bank leverage from that field.
- No USD/VND series exists in the catalog. Answer FX questions from the company's own FX lines and state the rate assumption.

## Writing the answer

State the as-of date, the number, the unit, and the endpoint that produced it. Label each claim `measured`, `derived`, `inferred`, or `guess`. Separate what the data shows from what you think it means. When the data cannot settle the question, say so and name the call that would settle it.

## Extending

`scripts/check.py` validates the skill and every endpoint named in the docs against the live Swagger. Run it after editing any file:

```bash
python3 -m unittest discover -s tests   # 34 unit tests, no network
python3 scripts/check.py                # docs, links, endpoint claims, CLI shape
python3 scripts/check.py --live         # unit and identity invariants against the API
```

`--live` proves the promises the docs make: market cap divided by shares lands on the closing price, turnover divided by volume lands on the average price, ROE computed from profit and equity matches the reported ratio, and FCF equals operating cash flow minus capex.
