# FireAnt API

`https://api.fireant.vn`, Swagger 2.0 at `/swagger/docs/v1`, 607 documented paths. Most of the surface is account, broker, IR and admin endpoints that need a real user. This file covers what an anonymous token can read.

## Auth

```bash
curl -s -X POST https://api.fireant.vn/authentication/anonymous-login \
  -H 'Content-Type: application/json' -d '{}'
```

Returns `accessToken`, a JWT with a long expiry and scopes for symbols, macro, IR, posts and bonds. Send it as `Authorization: Bearer <token>`. `scripts/fa.py` does this, caches the token at `~/.cache/vn-market/token.json`, and refreshes when fewer than 5 minutes remain. Override the cache root with `VN_MARKET_CACHE`.

A missing or expired token gives 401, not 403. A wrong parameter gives 404 or 400 with an English or Vietnamese message body, sometimes HTML.

## Endpoint map

Verified against live calls on 2026-12-08. `fa` column is the CLI command that wraps it.

### Symbols

| Endpoint | Params | Notes | fa |
|---|---|---|---|
| `GET /symbols/search` | `keywords` (required) | name or ticker, returns listings only | `search` |
| `GET /search` | `keywords` (required), `type`, `limit`, `lang` | mixed types: symbol, news, post, user | `get` |
| `GET /symbols/{symbol}` | | listing row: `type`, `exchange`, `industryCode`, `icbCode` | `symbol` |
| `GET /symbols/{symbol}/historical-quotes` | `startDate`, `endDate` (required), `offset`, `limit` | one row per session, `unit` carries the price scale | `price` |
| `GET /symbols/movers` | `topType` Gainers, Losers, Actives; `exchange`; `count` | returns tickers only | `movers` |
| `GET /symbols/contribute-to-index` | `index` | index points per constituent | `contributors` |
| `GET /symbols/proprietary-trading-value` | `count` | proprietary net value, VND | `get` |

### Fundamentals

| Endpoint | Params | Notes | fa |
|---|---|---|---|
| `GET /symbols/{symbol}/fundamental` | | market cap, 52 week, beta, ownership, P/E, EPS | `valuation` |
| `GET /symbols/{symbol}/estimated-price` | | DCF, P/E, P/B, Graham variants, `null` for many tickers | `valuation` |
| `GET /symbols/{symbol}/financial-data` | `type` Y or Q, `count` | about 300 fields per period | `financials` |
| `GET /symbols/{symbol}/financial-data-by-period` | `year`, `quarter` (0 for annual) | one period, same field set | `get` |
| `GET /symbols/{symbol}/financial-reports` | `type` BS or IS, `period` Y or Q, `limit`, `compact` | headline lines only, 3 or 5 rows, `compact` is ignored | `statement` |
| `GET /symbols/{symbol}/financial-indicators` | | 20 ratios with `industryValue` and `change` | `indicators` |
| `GET /symbols/{symbol}/dividends` | | annual cash and stock dividends | `dividends` |
| `GET /symbols/{symbol}/timescale-marks` | `startDate`, `endDate` (required) | filings, dividends, AGM as dated labels | `events` |
| `GET /symbols/{symbol}/profile` | | company profile text, address, officers block | `get` |
| `GET /symbols/{symbol}/holders` | | major shareholders with `ownership` fraction | `holders` |
| `GET /symbols/{symbol}/officers` | | board and management | `officers` |
| `GET /symbols/{symbol}/subsidiaries` | | stakes in listed companies | `subsidiaries` |
| `GET /symbols/{symbol}/holder-transactions` | | registered and executed insider trades | `insiders` |
| `GET /symbols/{symbol}/transactions` | | organization transactions | `get` |
| `GET /symbols/{symbol}/rrg` | `startDate`, `endDate` (required) | `rs`, `rm` per day | `get` |
| `GET /symbols/{symbol}/bonds` | | bonds issued by the company | `get` |
| `GET /symbols/{symbol}/warrant-info` | | covered warrant terms | `get` |
| `GET /symbols/{symbol}/commodity-contract` | | futures contract terms | `get` |
| `GET /instruments` | | 3,799 rows: stocks, warrants, futures. Filter `type == "stock"` for equities | used by `screen` |

### Cross section

| Endpoint | Params | Notes | fa |
|---|---|---|---|
| `GET /industries` | | ICB tree, 4 levels, `level` field per row | `sectors` |
| `GET /industries/current-stats` | | 189 rows of industry index stats | `sectors --stats` |
| `GET /industries/{code}/current-stats` | | one industry | `sector` |
| `GET /industries/{code}/rrg` | `startDate`, `endDate` | sector rotation series | `sector --rrg` |
| `GET /icb` | | flat ICB list with level | `get` |
| `GET /icb/statistics` | | 197 rows, 2, 4, 6, 8 digit codes | `sectors --stats --level 1` |
| `GET /icb/{code}/symbols` | | often empty, do not depend on it | `get` |
| `GET /icb/latest-index` | | ICB index levels | `get` |
| `GET /symbols/contribute-to-index` | `index` | concentration of the day's move | `contributors` |

### Macro

| Endpoint | Params | Notes | fa |
|---|---|---|---|
| `GET /macro-economic/sources` | | 28 sources with counts and coverage | `macro sources` |
| `GET /macro-economic/indicators` | `source`, `search`, `limit`, `offset` | indicators per source, with dimensions | `macro indicators` |
| `GET /macro-economic/indicators/{source}/{indicator}` | | measures, frequencies, dimension values | `get` |
| `GET /macro-economic/series` | `source`, `indicator`, `item`, `measure`, `frequency`, `search`, `limit` | series metadata plus `latest` block | `macro series` |
| `GET /macro-economic/series/{uid}/data` | `from`, `to`, `limit` | observations | `macro data --uid` |
| `GET /macro-economic/series/{uid}/vintages` | | every publication of every period, for point in time work | `get` |
| `GET /macro-economic/series/{uid}/derived` | | owner computed growth measures | `get` |
| `GET /macro-economic/data` | multiple series at once | comparison pulls | `get` |
| `GET /macro-economic/events` | `from`, `to`, `scope`, `exposure`, `type`, `channel`, `minImpact`, `search` | dated events with impact | `macro events` |
| `GET /macro-economic/events/categories` | | categories and transmission channels | `get` |
| `GET /macro-economic/omo/positions` | | central bank open market operations | `get` |
| `GET /macro-data/types` | | legacy macro groups | `macro types` |

### News and research

| Endpoint | Params | Notes | fa |
|---|---|---|---|
| `GET /posts` | `symbol`, `type` 0 social 1 news, `limit` | community and news feed | `news` |
| `GET /symbols/{symbol}/posts` | `limit`, `offset` only | passing `symbol` here returns 404 | `news SYM` |
| `GET /posts/popular-symbols/{period}` | `1w`, `1m` | most discussed tickers | `get` |
| `GET /reports/search` | `startDate`, `endDate` (required), `symbol`, `keywords`, `categoryID` | returns `{total, reports}` | `reports` |
| `GET /reports/categories` | | report categories | `get` |
| `GET /feed/for-you` | | personalized, needs a real account | |

### Blocks that need a real account

`/me/*`, `/broker-users/*`, `/v2/broker-users/*`, `/mxv/*`, `/ir/{symbol}/*` write paths, `/admin/*`, `/excel/templates` write paths, `/surveys/*`, `/rooms/*`. Anonymous calls return 401 or an empty result. Do not build a playbook on them.

## Known traps

- Required query params are enforced by routing, not validation, so a missing one shows up as 404 with the full URL in the message.
- `/symbols/{symbol}/financial-reports` needs `type`. Without it the route does not match.
- `/bonds/categories` needs `option` (0 issuer, 1 type, 2 rate type, 3 currency, 4 exchange, 5 ICB, 6 form, 7 method, 8 status). Without it the path falls through to the bond detail route and returns `Không tìm thấy mã trái phiếu`.
- `/search` needs `keywords`, not `keyword` or `q`.
- `limit` default is 20 and `offset` starts at 0 on every paginated endpoint. A short page with `count == limit` means there is more.
- `/symbols/all-financial-data` is heavy and can time out. `fa screen` avoids it by pulling `financial-indicators` per symbol with concurrency and a 12 hour cache.
- Numbers arrive as floats with long tails such as `99.60199443847631`. Round for display and keep the raw value in the trail.

## Raw passthrough

`fa get` covers the rest of the 607 paths:

```bash
fa get /symbols/VCB/financial-data-by-period --query year=2025 --query quarter=0
fa get /macro-economic/events/categories
fa get /posts/popular-symbols/1w
```

It prints the same envelope and keeps the `params` you sent, so a claim stays reproducible.
