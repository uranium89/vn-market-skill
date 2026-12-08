# Field map

`fa financials SYM --period Y --count 1` returns one object per period with a `financialValues` map. General companies carry about 340 fields, banks about 298, and the sets diverge. This file names the ones worth using.

Discover the full set for any ticker:

```bash
fa financials VCB --count 1 | python3 -c "import json,sys; print('\n'.join(sorted(json.load(sys.stdin)['data'][0]['financialValues'])))"
```

## Scale

Everything denominated in money is VND, raw. A bank with 2.44 quadrillion VND of assets prints `2442279166000000`. Convert for the reader, not for the calculation: keep VND in the working data, present in nghìn tỷ or trillion, and say which.

## Income statement

| Field | Meaning |
|---|---|
| `TotalRevenue` | gross revenue, includes non operating for corporates |
| `NetSale` | net revenue after returns and discounts, the usual "revenue" for a manufacturer |
| `CostOfGoodSold`, `GrossProfit` | cost and gross profit |
| `FinancialExpense`, `InterestExpense` | financing cost, with the debt part split out |
| `SellingExpense`, `ManagingExpense` | operating cost buckets |
| `NetProfitFromOperatingActivity` | operating profit |
| `OtherProfit`, `ProfitBeforeTax` | below the line items and pre tax profit |
| `ProfitAfterTax` | net profit including minorities |
| `ParentCompanyShareholderProfitAfterTax` | net profit attributable to shareholders, use this for EPS style work |
| `EBIT`, `EBITDA`, `CoreEBIT`, `CoreEBITDA` | operating earnings, "Core" strips one offs |

Bank replacements: `InterestAndSimilarIncome`, `InterestAndSimilarExpense`, `NetInterestIncome`, `TotalOperatingIncome`, `TotalOperatingExpense`, `NetProfitFromServiceActivity`, `NetProfitFromTradingOfTradingSecurities`, `CreditRiskProvisionsExpense`, `ProfitAfterIncomeTaxOfBank`. `GrossProfit` and `NetSale` exist but do not mean what they mean for a manufacturer.

## Balance sheet

| Field | Meaning |
|---|---|
| `TotalAsset`, `TotalCurrentAsset`, `TotalNonCurrentAsset` | size and shape |
| `Cash`, `CashEquivalent`, `ShortTermFinancialInvestment` | liquidity |
| `TotalInventory`, `TotalShortTermReceivable`, `ShortTermAccountReceivable` | working capital |
| `TotalDebt`, `TotalShortTermDebt`, `TotalLongTermDebt` | gross debt |
| `ShortTermInterestBearingDebt`, `LongTermInterestBearingDebt` | debt that carries interest, the one to use for coverage |
| `StockHolderEquity`, `TotalStockHolderEquity` | equity, two spellings for the same idea |
| `PaidInCapital`, `RetainedProfit`, `AccumulatedDeficit` | capital structure |
| `GoodWill`, `IntangibleAsset`, `TangibleAsset` | book value quality |

Bank replacements: `CustomerLoan`, `CustomerLoanAfterProvision`, `ProvisionForCustomerLoanLoss`, `DepositOfCustomer`, `DepositAndBorrowingFromOtherCreditInstitution`, `InvestmentSecurities`, `TotalInterestEarningAsset`, `CharterCapital`, `TotalEquity`.

## Cash flow

`CashflowFromOperatingActivity`, `CashflowFromInvestingActivity`, `CashflowFromFinancingActivity`, `CAPEX`, `FCF`, `DepreciationAndAmortization`, `ChangeInWorkingCapital`.

`FCF` is defined by the API, not by you. Do not recompute it differently in one section and use theirs in another.

## Ratios

`PE`, `PB`, `PS`, `EVOverEBITDA`, `SalePerShare`, `BookValuePerShare`, `BasicEPS`, `DilutedEPS`, `ROE`, `ROA`, `ROCE`, `ROIC`, `GrossMargin`, `EBITMargin`, `OperatingMargin`, `PreTaxMargin`, `ROS`, `CurrentRatio`, `QuickRatio`, `CashRatio`, `InterestCoverageRatio`, `TotalDebtOverEquity`, `LongtermDebtOverEquity`, `TotalAssetTurnover`, `InventoryTurnover`, `ReceivableTurnover`, `TotalStockReturn`, `DividendYield`, `PayoutRatio`.

Bank only: `NIM`, `YOEA`, `COF`, `CIR`, `CLR`, `LDR`, `LAR`, `NPLToLoan`, `CAR`, `EquityToLoan`, `EquityToAsset`, `LoanlossReservesToNPL`, `ProvisionChargesToLoan`, `CostToAsset`.

Ratios are stored as percent for the percent named ones (ROE 17.48 means 17.48%) and as multiples for P/E, P/B, P/S. `DividendYield` in `fundamental` is a fraction, so 0.0084 is 0.84%. Check the field, not the habit.

## Growth

`ProfitGrowth`, `SaleGrowth`, `ProfitBeforeTaxGrowth`, `ProfitAfterTaxGrowth`, `TotalAssetGrowth`, `EquityGrowth`, `DilutedEPSGrowth`, each with suffixes:

- `_TTM` trailing twelve months against the prior trailing twelve months
- `_LFY` last full year
- `_03Yr` three year
- `_MRQ`, `_MRQ2` most recent quarter, and the one before
- `_YoY`, `_QoQ` where offered

`ProfitGrowth` on a Q2 row is Q2 against Q2, not against Q1. Confirm which suffix you are reading before writing "grew".

## Relative and quality

- `Sector*`: the same metric across the ICB industry. `SectorPE`, `SectorPB`, `SectorROE`, `SectorTotalDebtOverEquity`, and dozens more. Use these for "against peers" instead of computing your own average.
- `PiotroskiFScore`: 0 to 9 quality score.
- `ManufacturingZScore` or `NonManufacturingZScore`, plus `ManufacturingStatus` and rating fields: distress screen.
- `ROAScore`, `CFOScore`, `AccrualScore`, `DeltaLeverScore`, `DeltaLiquidScore`, `DeltaMarginScore`, `DeltaTurnScore`: components behind the score.

## Forward looking

`PlanningRevenue`, `PlanningNetSale`, `PlanningProfitBeforeTax`, `PlanningProfitAfterTax`, `PlanningEPS`, `PlanningCashDividend`, `PlanningStockDividend`. These are the company's own published plan for the year. Label them "company plan" and never let them stand in for a forecast.

## Corporate actions and market data inside financials

`CashDividend`, `StockDividend`, `AvgShareInPeriod`, `ShareAtPeriodEnd`, `AvgPriceInPeriod`, `PriceAtPeriodEnd`, `AvgMarketCapInPeriod`, `MarketCapAtPeriodEnd`.

## Statements

`fa statement` returns `{symbol, columns, rows}` where each row is `[name in Vietnamese, field code, values by period]`.

- Balance sheet codes: `Asset`, `Liability`, `Equity`.
- Income statement codes: `Sales`, `GrossProfit`, `OperatingProfit`, `NetProfit`, `NetProfit_PCSH`.

That is the whole summary, whatever `compact` says. For line items use `fa financials`.

## Indicators endpoint

`fa indicators SYM` returns 20 rows: `name`, `shortName`, `value`, `industryValue`, `change`, `group`, `groupName`. Groups are `Định giá`, `Khả năng sinh lợi`, `Sức mạnh tài chính`, `Hiệu quả quản lý`, `Khả năng hoạt động`. The bank set includes `NIM`, `CIR`, `LDR`, `%Nợ xấu` and skips `GrossMargin`.
