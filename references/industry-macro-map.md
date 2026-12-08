# Industry to macro map

`scripts/pack.py` holds the authoritative map in `MACRO_MAP`, keyed by `icbCode[:4]` which is ICB level 2. This file explains the reasoning so you can extend or override it, and so you can tell when a mapping is wrong for a specific company.

The pack picks one series per source and indicator, prints the series name, item, measure, unit, area and frequency, and carries the last twelve observations. Read those fields before using a number.

## The twenty groups

| Code | Nhóm ICB cấp 2 | Kênh cầu (VN) | Kênh chi phí (VN) | Kênh cầu ngoài | Kênh chi phí ngoài |
|---|---|---|---|---|---|
| 1010 | Công nghệ thông tin | IIP, xuất khẩu, FDI | PMI, giá nguyên liệu | Sản xuất CN Trung Quốc | PMI Mỹ |
| 1510 | Viễn thông | Bán lẻ, CPI | | PMI Mỹ | |
| 2010 | Chăm sóc sức khỏe | Bán lẻ, CPI, vốn ngân sách | | PMI Mỹ | |
| 3010 | Ngân hàng | Tín dụng, lãi suất liên ngân hàng | Nợ xấu hệ thống | Lãi suất chính sách Mỹ, tín dụng/GDP | |
| 3020 | Dịch vụ tài chính | Lãi suất liên ngân hàng, lợi suất TPCP | | Lãi suất chính sách Mỹ | |
| 3030 | Bảo hiểm | Lợi suất TPCP, CPI | | Lãi suất chính sách Mỹ | |
| 3510 | Bất động sản | Tín dụng, vốn đầu tư, CPI | Lợi suất TPCP | Bất động sản Trung Quốc, giá nhà BIS | Lãi suất chính sách Mỹ |
| 4010 | Ôtô và linh kiện | Bán lẻ, nhập khẩu | | Bán lẻ Trung Quốc | |
| 4020 | Hàng tiêu dùng cá nhân | Bán lẻ, xuất khẩu, CPI | | Bán lẻ Trung Quốc | PMI Mỹ |
| 4030 | Truyền thông | Bán lẻ, CPI | | PMI Mỹ | |
| 4040 | Bán lẻ | Bán lẻ, CPI, lao động | | Bán lẻ Trung Quốc | |
| 4050 | Du lịch và giải trí | Khách quốc tế, bán lẻ | Giá xăng dầu | PMI Mỹ | |
| 4510 | Thực phẩm và đồ uống | Bán lẻ, CPI, xuất khẩu | Giá nguyên liệu | CPI Trung Quốc | PMI Mỹ |
| 4520 | Cửa hàng tiện lợi | Bán lẻ, CPI | | Bán lẻ Trung Quốc | |
| 5010 | Xây dựng và vật liệu | Vốn đầu tư, IIP, tín dụng | Giá nguyên liệu | Đầu tư TSCĐ Trung Quốc | PMI Mỹ |
| 5020 | Sản phẩm công nghiệp | IIP, vốn đầu tư, xuất khẩu | | PMI Mỹ, sản xuất CN Trung Quốc | |
| 5510 | Tài nguyên cơ bản (thép, khoáng sản) | IIP, vốn đầu tư, xuất khẩu | Giá nguyên liệu | PMI, PPI TQ, đầu tư TSCĐ TQ, bất động sản TQ | |
| 5520 | Hóa chất | IIP, xuất khẩu | Giá nguyên liệu | PPI TQ, PMI Mỹ, PMI TQ | |
| 6010 | Năng lượng | IIP, xuất khẩu | Giá xăng dầu | PPI TQ, PMI Mỹ | |
| 6510 | Hạ tầng và tiện ích | IIP, vốn đầu tư, tín dụng | | Lãi suất chính sách Mỹ | PMI Mỹ |

A company outside these groups falls back to GDP, CPI, IIP, credit, US policy rate, PMI US, PMI China. The pack sets `macro.mapped` to false so the report can say the mapping is generic.

## Series selection rules

For each source and indicator the pack scores candidate series: a named item and measure role from `PREFERENCES` first, then total over item, level or year on year over others, monthly or quarterly over annual, the requested area, then observation count. It prints the chosen series so a wrong pick is visible.

`PREFERENCES` exists because several indicators hold many items under one name. `nso/cpi` alone carries the headline CPI, food, gold, and the dollar. Without the preference the pack would pick whichever item happened to score highest.

If the best candidate does not match the requested area the pack returns `missing` instead of a neighbouring country. A missing series is a fact to report, not a hole to fill.

## Traps

- **NBS items are single commodities.** `mop_price_nbs` returns one product, for example lead ingot, not an index of producer goods. The map uses `ppi_nbs` instead for a broad input price signal. If you need one commodity, query it explicitly with `fa macro series --search`.
- **Customs `export` is total value in USD**, monthly. To size an export exposure you need the product breakdown: `fa macro series --source customs --search "<tên hàng>"`.
- **`Dư nợ tín dụng` is a level**, printed in billion VND. The growth rate is a different measure, such as `yoy` on the same indicator. Pick by `measureName`.
- **`iip` prints an index** where the same month last year is 100, so 118.6 means plus 18.6% year on year, not 118.6% growth. `nso` sells the same convention for CPI and retail sales, so 103.14 is plus 3.14%.
- **`gia_nvl` is quarterly.** It cannot describe the current month.
- **`pmi` above 50 means expansion**, and the series is a diffusion index, not a percent.
- **No USD/VND series exists in this catalog.** The IMF exchange rate indicator carries no Vietnam area. For FX questions, use the company's own FX sensitive lines and state the rate assumption.

## Adding a group

Add an entry to `MACRO_MAP` with three or four elements per row: source, indicator, Vietnamese label, and optionally an area code. Verify the indicator exists first:

```bash
fa macro indicators --source nbs --search property
fa macro series --source nbs --indicator real_estate_nbs --limit 3
```

Then rebuild the pack and confirm the chosen series is the one you meant. A mapping that silently resolves to the wrong area is worse than no mapping.
