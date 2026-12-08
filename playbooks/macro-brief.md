# Macro brief

**Goal.** A dated read of the Vietnamese macro backdrop, tied to the sectors it moves, using the series that actually exist in the dataset.

## Calls

```bash
fa macro sources
fa macro indicators --source nso --search cpi
fa macro series --source nso --indicator cpi --frequency M --limit 5
fa macro data --uid <uid> --from -24m
fa macro series --search "lãi suất" --frequency M --limit 5
fa macro series --source sbv --search tin dung --limit 5
fa macro events --from -90d --to 90d --scope vietnam --exposure high
fa macro events --from -90d --scope global --exposure high
```

## Covered by the API

28 sources, including `nso` for GDP, CPI, industrial production, retail sales and trade, `sbv` for credit and money, `customs` for export and import detail by product, `bank_rates` for deposit and lending rates by bank, `hnx` for government bond yields, `pmi` for the manufacturing PMI, `fia` for FDI, `vsdc` for market accounts, `gold` for domestic gold prices, `treasury` and `imf` and `worldbank` for external context, `province_stats` for provincial data.

Each series row carries a `uid`. One indicator has many series because of item, measure, area, partner, and frequency. Always search, then read `measureName`, `frequency`, and `unitName` before using a value.

## Steps

1. **Pick the question.** Inflation, growth, liquidity, currency, or external. Do not produce a "macro update" that is a list of every series you found.
2. **Find the series.** `fa macro series --search` then filter by `frequency`, `measureRole` (`level`, `yoy`, `mom`, `index_yoy`), and `area`. Print `uid` so the reader can rerun.
3. **Read the latest block.** `period`, `value`, `unitName`, `status`, `stage`, `loadedAt`, `previousPeriod`, `previousValue`, `change`. Say when the period ended and when it was loaded. A number loaded today about a quarter that ended in September is not today's news.
4. **Get the path.** `fa macro data --uid` for 24 months. A single print tells you nothing about trend.
5. **Check for revisions.** `/macro-economic/series/{uid}/vintages` for anything where "the market expected" depends on what was known at the time.
6. **Calendar.** Upcoming `events` with `exposure` high, both Vietnam and global. These are the dates on which the view can change.
7. **Transmission.** Name the sector path explicitly: policy rate down, deposit rates down, bank NIM pressure with a lag, real estate and consumer credit later. Each link is `inferred` until you show the series for it.

## Checks

- Percent measures and index measures are not interchangeable. A CPI index at 102.94 is not 102.94% inflation.
- `changePercent` on a series is the change against `previousValue`, not year on year, unless the `measureRole` says so.
- Area and partner dimensions change a total into a subset. `partner=none` is the total.
- Events have an impact score and an exposure rating. A global event marked low exposure to Vietnam should not lead the brief.
- One month of data is not a trend. Two prints are not a trend either.

## Output

The question, the three series that answer it with `uid` and period, a small table of the last six prints, the two events that could move it, the sector consequence with its label, and the release date to check next.
