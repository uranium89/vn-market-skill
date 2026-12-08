# Vietnamese terms

The report is written in Vietnamese, the data arrives with Vietnamese labels, and the field codes are English. This file maps between them so a label is never guessed.

## Statement labels to field codes

`fa statement` returns rows of `[nhãn tiếng Việt, mã trường, giá trị...]`. The labels you will meet:

| Nhãn | Mã trường | Nghĩa |
|---|---|---|
| DT thuần | `Sales` | doanh thu thuần |
| LN gộp | `GrossProfit` | lợi nhuận gộp |
| LN từ HĐKD | `OperatingProfit` | lợi nhuận từ hoạt động kinh doanh |
| LNST | `NetProfit` | lợi nhuận sau thuế, gồm cổ đông thiểu số |
| LNST (CĐ cty mẹ) | `NetProfit_PCSH` | phần thuộc cổ đông công ty mẹ, dùng cho EPS |
| Tài sản | `Asset` | tổng tài sản |
| Tổng nợ | `Liability` | tổng nợ phải trả |
| Nguồn VCSH | `Equity` | vốn chủ sở hữu |
| Cho vay KH | `CustomerLoan` | dư nợ cho vay khách hàng, ngân hàng |
| Tiền gửi KH | `CustomerDeposit` | tiền gửi khách hàng, ngân hàng |
| Thu nhập lãi & DV | `Sales` trên hàng ngân hàng | thu nhập lãi và dịch vụ |
| LN từ lãi & DV | `InterestProfit` | lãi thuần từ hoạt động tín dụng |

## Ratio names in `fa indicators`

`financial-indicators` returns `name` in Vietnamese and `shortName` as the code. Group names: `Định giá`, `Khả năng sinh lợi`, `Sức mạnh tài chính`, `Hiệu quả quản lý`, `Khả năng hoạt động`.

| shortName | Nghĩa | Đơn vị |
|---|---|---|
| P/E, P/B, P/S | định giá trên lợi nhuận, vốn chủ, doanh thu | lần |
| EPS | lợi nhuận trên mỗi cổ phiếu | VND |
| %Lãi ròng | biên lợi nhuận ròng | % |
| ROE, ROA | lợi nhuận trên vốn chủ, trên tài sản | % |
| NIM | biên lãi thuần, ngân hàng | % |
| COF | chi phí vốn, ngân hàng | % |
| CIR | chi phí trên thu nhập, ngân hàng | % |
| LDR | dư nợ cho vay trên tiền gửi | % |
| LAR | tài sản sinh lãi trên tổng tài sản | % |
| CLR | chi phí dự phòng trên dư nợ | % |
| %Nợ xấu | nợ nhóm 3 đến 5 trên dư nợ | % |
| YOEA | thu nhập trên tài sản sinh lãi | % |
| PCL | chi phí dự phòng tín dụng | % |
| LLRL, LLRNPL | dự phòng trên dư nợ, dự phòng trên nợ xấu | % |

## Units

- `đồng` is VND. `nghìn đồng` is a thousand VND and is the unit of quote prices before `unit` is applied.
- `tỷ đồng` is a billion VND. `nghìn tỷ` is a thousand billion, or 10^12 VND.
- `CP` means cổ phiếu, a share. `KL` means khối lượng, volume in shares.
- `%/năm` is an annualised rate. `điểm` is an index point, not money.

Say the scale once per table. HPG's market cap is 169,703,586,852,000 VND, which is 169.7 nghìn tỷ, and "169.703 nghìn tỷ" is unreadable.

## Market words the reader expects

| Vietnamese | English | Field or source |
|---|---|---|
| vốn hoá | market capitalisation | `fundamental.marketCap` |
| giá đóng cửa | close | `priceClose` × `unit` |
| giá tham chiếu | reference price | `priceBasic` × `unit` |
| giá trần, giá sàn | ceiling, floor | ±7% HSX, ±10% HNX, ±15% UPCOM |
| thanh khoản, giá trị khớp | turnover | `totalValue` |
| khối ngoại mua ròng | foreign net buy | `buyForeignValue - sellForeignValue` |
| room ngoại | foreign ownership room | `currentForeignRoom` |
| tự doanh | proprietary trading | `propTradingNetValue` |
| cổ tức tiền mặt | cash dividend | `cash_dividend`, VND per share |
| cổ tức cổ phiếu | stock dividend | `stock_dividend`, percent of shares |
| tỷ lệ chi trả | payout ratio | `payout_ratio_pct` |
| nợ ròng | net debt | `net_debt`, null for banks |
| đòn bẩy | leverage | `net_debt_to_equity_x` |
| biên gộp | gross margin | `gross_margin_pct` |
| dòng tiền tự do | free cash flow | `fcf` |
| kế hoạch lợi nhuận | profit plan | `plan_profit`, set at the AGM |

## Writing rules

Use the Vietnamese label with the field code in parentheses the first time a number appears, for example "lợi nhuận sau thuế thuộc cổ đông công ty mẹ (`ParentCompanyShareholderProfitAfterTax`)".

Do not translate a field name into a different concept. `NetProfit` is not "lợi nhuận thuần" in the sense of excluding minorities, it includes them. Use `NetProfit_PCSH` when you mean the parent share.

Keep tickers, ratios, and units in Latin characters. A Vietnamese reader expects P/E to stay P/E.
