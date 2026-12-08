# Like for like

A ranking is a claim that the numbers are comparable. Make that true before you rank.

## Check the company type first

`fa financials SYM --count 1` includes `CompanyType`. A `Bank` has no meaningful `NetSale` or `GrossProfit`. Its revenue is `TotalOperatingIncome`, its margin is `NIM`, its leverage is the business model, and a 90% debt to asset ratio is normal while the same number on a steel maker is a warning.

Never put a bank and a manufacturer in one P/E or ROE ranking without splitting the table and saying why.

## Which profit

- `ProfitAfterTax` includes minorities.
- `ParentCompanyShareholderProfitAfterTax` is what belongs to the listed shareholder.
- `NetProfit_PCSH` in the statement endpoint is the same idea under a different name.

Use the parent figure for per share work. Say which one you used.

## Which period

`_TTM` is trailing twelve months, `_CUM` is year to date, a bare field is the row's own period. A half year `ProfitAfterTax` against a full year is not a 50% collapse.

## Which peer set

Three options, in order of preference:

1. `Sector*` fields and `industryValue` from `fa indicators`: the API's own industry aggregate, same period, same definition.
2. Same ICB level 4 code from `fa symbol`, then screen that set.
3. Your hand picked peers, with the reason each one belongs.

A hand picked peer set that happens to make the target look cheap is a conclusion looking for evidence.

## Which size

An industry aggregate is dominated by its largest member. When you say "the banking sector trades at 7.3x", name the two or three names that drive it, and check whether the median tells a different story. `fa screen --symbols ...` on the sector's largest names is enough to show the spread.

## Which currency of truth

Consolidated versus parent statements, audited versus provisional quarters, and adjusted versus reported earnings all coexist in the dataset. Pick one convention per comparison and write it down. Mixing them inside one table is not a rounding issue.
