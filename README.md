# vn-market

An agent skill for Vietnam market research on the FireAnt public API. Version 1.4.0.

An agent skill for Vietnam market research on the FireAnt public API. Prices, financials, ratios, ownership, sectors, macro series, and events, behind one CLI and a set of playbooks that keep the analysis honest.

Works with Claude Code, OpenCode, Codex, and any agent that can read a `SKILL.md` and run a shell command.

## Why

An LLM asked about a Vietnamese stock will produce a plausible P/E from memory. The P/E is wrong, the price is stale, and the units are a guess. This skill removes the guess: every number in an answer must come from a command that ran, with the date and endpoint attached.

```
fa price VCB --from 2026-12-01 --to 2026-12-07 --vnd --change
{"source": "fireant", "endpoints": ["/symbols/VCB/historical-quotes"],
 "fetched_at": "2026-12-08T08:14:49+07:00",
 "units": {"price": "VND (already multiplied)", "totalValue": "VND"},
 "count": 2,
 "data": [{"date": "2026-12-07T00:00:00", "priceClose": 49650.0, "changePercent": -0.3, ...}]}
```

## Install

```bash
git clone https://github.com/uranium89/vn-market-skill.git
cd vn-market-skill
./install.sh                 # links into every agent directory it finds
```

Or place it by hand, symlink or copy, into one of:

| Agent | Directory |
|---|---|
| Claude Code | `~/.claude/skills/vn-market` |
| OpenCode | `~/.config/opencode/skills/vn-market` |
| Either, per project | `.claude/skills/vn-market` or `.opencode/skills/vn-market` |
| Codex | `~/.codex/skills/vn-market` |
| Cursor, others | point your `AGENTS.md` at `vn-market/SKILL.md` |

Codex reads `$CODEX_HOME/skills/<name>`. Its `workspace-write` sandbox blocks network by default, and the API needs it. Add to `~/.codex/config.toml`:

```toml
[sandbox_workspace_write]
network_access = true
```

The CLI caches the token under `~/.cache/vn-market`, which sits outside a Codex workspace. If that write is blocked, set `VN_MARKET_CACHE` to a path inside the workspace.

`./install.sh --copy` copies instead of linking. `./install.sh --dir /some/skills` targets a specific root. Re-running is safe.

Requires Python 3.8 or newer. No packages, no API key. The first call authenticates anonymously and caches a token at `~/.cache/vn-market/token.json`.

## Use

Ask your agent a question and it loads the skill:

> What did the Vietnamese market do today, and which sectors led?

> Is HPG cheap against its peers, and what would change that view?

> Screen HSX for profitable companies under 12x earnings and tell me which three survive a closer look.

> What does the macro calendar look like for the next month, and which sectors does it hit?

The agent routes to a playbook, runs the calls, and writes an answer where every number has a date and a source.

## Chart report

```bash
python3 scripts/pack.py HPG --out /tmp/HPG.json
python3 scripts/report.py /tmp/HPG.json --out HPG.html
```

One self contained HTML file, about 90 KB, no network and no JavaScript. Charts are hand written SVG from `scripts/chart.py`, so the skill stays dependency free and the output prints to A4.

The page carries the header and six KPIs, price with turnover, revenue and profit bars against gross margin and ROE, free cash flow against owner earnings with capex intensity, a peer valuation map of P/E against ROE with the company highlighted, the industry index, the seven Buffett tests with their thresholds, the red flag list, Vietnam and world macro series as sparklines, the ten largest shareholders, dividends, events, insider trades, and the endpoint appendix.

Numbers use Vietnamese conventions throughout, dot for thousands and comma for decimals, and every chart carries the unit in its caption.

## Value investing filter

`playbooks/buffett-lens.md` runs a company through the criteria Buffett and Munger describe publicly, translated into fields FireAnt actually has. `references/buffett-munger-checklist.md` gives each test, its threshold, and what the data cannot settle.

`pack.py` computes them in `derived.buffett`:

- **Moat**, from median ROIC and ROE, gross margin against the ICB sector, and margin stability.
- **Owner earnings**, operating cash flow minus maintenance capex, where maintenance is the smaller of capex and depreciation.
- **The one dollar test**, market value created per dollar of earnings retained, which is immune to bonus shares.
- **Predictability**, from revenue and profit dispersion, margin stability, and free cash flow sign changes.
- **Red flags**, the inversion list, with the number behind each one.
- **Margin of safety**, owner earnings yield against the ten year government bond, and a no growth value bound.

Holding it against real companies is the point. For HPG the one dollar test reads 0.78x over 2020 to 2025, meaning 83.9 trillion VND retained produced 65.3 trillion of market value, while FPT reads 5.21x over the same window.

The playbook ends in one of four verdicts: passes the filter, right business at the wrong price, too hard, or fails. It never produces a price target.

## The eleven-question company report

`playbooks/company-report.md` turns one company into a report that answers eleven fixed questions: world macro fit, Vietnam macro fit, position against global and domestic peers, defensibility of a leading product, capital intensity, free cash flow quality, dividends, leadership conduct, and rate and FX sensitivity.

One call collects the evidence:

```bash
python3 scripts/pack.py HPG --out /tmp/HPG.json
```

That is the company row, valuation, a year of price with 52 week position, six years of annuals, eight quarters, ratios, ownership, dividends, the event timeline, industry stats, the ICB level 4 peer table, and the macro series mapped to the industry. The `derived` block computes capex intensity, FCF stability, dilution, plan-versus-actual profit, interest coverage, and for banks NIM, CIR, NPL and CAR. Its `signals` block turns those into labelled rules, including the profit hit from a one point rate rise, so two reports on two companies reach verdicts the same way.

Two answers are deliberately limited. FireAnt has no global peer data and no product level market share, so those sections say `Không đủ dữ liệu` and name what would close the gap, rather than inventing a ranking.

## Commands

```bash
fa auth                                  # token status
fa search vietcombank                    # name to ticker
fa symbol VCB                            # exchange, type, ICB codes
fa price VCB --from -90d --vnd --change  # OHLCV with percent moves
fa valuation VCB                         # market cap, 52 week, model prices
fa financials VCB --period Y --count 5   # ~300 fields per period
fa statement VCB --statement IS          # headline income lines
fa indicators VCB --group "định giá"     # 20 ratios with industry values
fa holders VCB; fa insiders VCB; fa officers VCB; fa events VCB
fa dividends VCB; fa news VCB; fa subsidiaries VCB
fa movers --top gainers --exchange HSX   # tickers only, price them yourself
fa contributors --index VNINDEX          # index points per name
fa sectors --stats --change --sort change --desc
fa sector 8350 --history --from -90d --change
fa sector 8350 --rrg --from -90d         # relative rotation
fa macro sources; fa macro series --search cpi
fa macro data --uid <uid> --from -24m
fa macro events --from -30d --scope vietnam --exposure high
fa reports --from -30d --symbol VCB
fa portfolio positions.csv               # value and weight a holdings file
fa screen --exchange HSX --where 'P/E>0,P/E<20,ROE>15' --sort ROE --desc
python3 scripts/pack.py HPG --out /tmp/HPG.json   # full report evidence pack
fa get /any/documented/path --query k=v  # raw passthrough
```

Every command prints `source`, `endpoints`, `fetched_at`, `units`, `count`, `data`. Use `--select a,b` to trim, `--pretty` to indent, `--max-age 300` to reuse a recent response.

## What is inside

```
SKILL.md                  router: one rule, task routing, command list, traps
playbooks/                market-pulse, company-brief, company-report (11 questions),
                          buffett-lens, screen-for-ideas, valuation-check,
                          sector-rotation, macro-brief, portfolio-review
principles/               evidence-or-silence, point-in-time, unit-discipline,
                          like-for-like, claim-labels, downside-first
references/               fireant-api, data-semantics, field-map, output-contract,
                          report-template, industry-macro-map, vietnamese-terms,
                          buffett-munger-checklist
scripts/fa.py             the CLI, stdlib only
scripts/pack.py           one company, every series a report needs, with derived metrics
scripts/report.py         pack to self contained HTML, charts and tables
scripts/chart.py          stdlib SVG line, bar, scatter and sparkline
scripts/check.py          validates frontmatter, links, and every endpoint claim
```

The playbooks are the product. Each one names the calls, the order, the checks that stop a wrong answer, and the shape of the output. The principles are short because each one changes a decision.

## Data

The FireAnt API at `https://api.fireant.vn`, Swagger at `/swagger/docs/v1`, 607 documented paths. This skill uses the subset readable with an anonymous token: symbols, quotes, fundamentals, financials, ownership, industries, macro, posts, reports, bonds.

Verified in December 2026 against the live API. `scripts/check.py` re-verifies every endpoint named in the docs and fails when one disappears.

Prices are as of the last completed session. Market structure rules such as price limits and tick sizes are not in the payload and are labelled as outside knowledge in the docs.

Not investment advice. The skill produces dated, traceable analysis of public data. It does not tell anyone what to buy.

## Develop

```bash
python3 -m unittest discover -s tests   # 68 unit tests for the maths and charts, no network
python3 scripts/check.py                # frontmatter, links, endpoint claims, CLI shape
python3 scripts/check.py --live         # unit and identity invariants against the live API
```

`--live` checks the promises the docs make. Market cap divided by shares must land on the closing price. Turnover divided by volume must land on the average price. ROE computed from profit and equity must match the reported ratio. FCF must equal operating cash flow minus capex. If a future API change breaks a unit, this fails before a report quotes it.

The unit tests cover the arithmetic that a wrong answer would hide in: CAGR, fraction to percent, FCF fallback, plan versus actual, the signal thresholds, and the rate shock.

Two code systems live in the API and both are needed: `industryCode` such as `8350` for `/industries/*` and `icbCode` such as `30101010` for `/icb/*`. Passing one to the other returns an empty list, not an error.

MIT licensed.
