# Report template

Copy the skeleton. Fill every section. Replace every placeholder. Write the report in the language the reader used; keep field names, tickers, and units as they come from the API.

## Header

```
BÁO CÁO DOANH NGHIỆP: <TÊN> (<TICKER>)
Sàn: <HSX/HNX/UPCOM>   Ngành ICB: <mã> - <tên>   Giá đóng cửa: <X> VND ngày <YYYY-MM-DD>
Vốn hoá: <X> nghìn tỷ VND   Vị thế 52 tuần: <X>%   Thanh khoản trung vị 20 phiên: <X> tỷ VND/ngày
Dữ liệu: FireAnt, lấy ngày <YYYY-MM-DD HH:MM +07>. Báo cáo không phải khuyến nghị đầu tư.
```

## Bảng kết luận

Fill this table first. It is the summary a reader will actually use.

| # | Câu hỏi | Kết luận | Độ tin cậy | Bằng chứng chính (có ngày) |
|---|---|---|---|---|
| 1 | Vĩ mô thế giới ủng hộ ngành | Ủng hộ / Trung tính / Bất lợi / Không đủ dữ liệu | cao / trung bình / thấp | |
| 2 | Vĩ mô Việt Nam ủng hộ ngành | | | |
| 3 | Vị thế trong ngành so với thế giới | | | |
| 4 | Vị thế trong ngành tại Việt Nam | | | |
| 5 | Sản phẩm top 1 thị trường ngách, khó thay thế | | | |
| 6 | Có cần đầu tư tài sản cố định nhiều | | | |
| 7 | Dòng tiền tự do dương và dễ dự đoán | | | |
| 8 | Có trả cổ tức | | | |
| 9 | Lãnh đạo chính trực | | | |
| 10 | Lãi suất tăng: lợi thế hay bất lợi | | | |
| 11 | Tỷ giá tăng: lợi thế hay bất lợi | | | |

## 1. Doanh nghiệp và mô hình kinh doanh

- Ngành ICB cấp 4, sản phẩm chính theo `profile_note`, quy mô: vốn hoá, doanh thu, lợi nhuận sau thuế của cổ đông công ty mẹ, số nhân viên nếu có.
- Một câu về cách công ty kiếm tiền: bán sản phẩm, cho vay, thu phí, hay thuê tài sản.
- Loại hình theo dữ liệu: `CompanyType` (`General` hoặc `Bank`). Mọi so sánh phía sau phải tôn trọng loại này.

## 2. Vĩ mô thế giới

Với mỗi kênh, nêu số mới nhất, kỳ, và hướng so với 6 và 12 kỳ trước.

| Kênh | Chuỗi | Kỳ | Giá trị | 6 kỳ trước | Diễn giải |
|---|---|---|---|---|---|
| Cầu bên ngoài | | | | | |
| Chi phí đầu vào | | | | | |
| Chi phí vốn | | | | | |

Kết luận một câu, nhãn `suy luận`. Nêu chuỗi nào sẽ lật lại kết luận.

## 3. Vĩ mô Việt Nam

Cùng cấu trúc: cầu trong nước, chi phí đầu vào, thanh khoản và lãi suất. Trích `pack.macro.vn` và nêu `uid` của chuỗi để người đọc chạy lại.

## 4. Vị thế trong ngành

### 4.1 Tại Việt Nam

| Chỉ tiêu | Công ty | Trung vị ngành (ICB cấp 4) | Nhận xét |
|---|---|---|---|
| Vốn hoá | | | |
| Hạng vốn hoá trong nhóm | | | |
| Thị phần doanh thu ngành | | | |
| Thị phần lợi nhuận ngành | | | |
| P/E, P/B | | | |
| ROE, ROA | | | |

Ghi rõ số doanh nghiệp trong nhóm so sánh và việc danh sách có thể bị giới hạn bởi API.

### 4.2 So với thế giới

Chỉ điền khi có nguồn bên ngoài kèm ngày. Nếu không, ghi `Không đủ dữ liệu` và liệt kê đúng các trường cần: vốn hoá, P/E, EV/EBITDA, biên gộp, ROE của 3 đến 5 doanh nghiệp cùng ngành trên thế giới.

## 5. Lợi thế cạnh tranh và sản phẩm

Bốn bằng chứng, mỗi cái một dòng: biên gộp bình quân và độ lệch chuẩn 6 năm; ROIC so với ngành; thị phần doanh thu và lợi nhuận; sản phẩm công ty tự công bố.

Kết luận chỉ được là `Có dấu hiệu lợi thế` hoặc `Không đủ dữ liệu`. Không khẳng định top 1 khi nguồn không có dữ liệu thị phần sản phẩm.

## 6. Cấu trúc vốn và đầu tư tài sản cố định

| Năm | Doanh thu | CAPEX | CAPEX/Doanh thu | FCF | Nợ ròng/Nguồn vốn CSH |
|---|---|---|---|---|---|

Thêm một câu về tỷ lệ CAPEX trên khấu hao và về phần lợi nhuận tăng thêm trên mỗi đồng vốn đầu tư thêm trong 3 năm.

## 7. Dòng tiền tự do

Số năm dương trên tổng số năm, hệ số biến thiên, số lần đổi dấu, biên FCF từng năm. Với ngân hàng, ghi rõ FCF không mang nghĩa thông thường.

## 8. Cổ tức

| Năm | Cổ tức tiền mặt (VND/CP) | Cổ tức cổ phiếu (%) | Tỷ lệ chi trả | Ghi chú |
|---|---|---|---|---|

Một câu về tính đều đặn và nguồn tiền trả cổ tức.

## 9. Ban lãnh đạo

Ba bằng chứng hành vi: kế hoạch lợi nhuận so với thực hiện (kèm số năm), thay đổi số lượng cổ phiếu so với tăng trưởng lợi nhuận, giao dịch của người nội bộ (khối lượng đăng ký và thực hiện, kèm ngày).

Kết luận: `Không có dấu hiệu bất thường trong dữ liệu` hoặc `Có điểm cần kiểm tra`. Không đánh giá phẩm chất cá nhân.

## 10. Lãi suất

Phân loại mô hình trước: đi vay ròng, tiền mặt ròng, ngân hàng, hay bất động sản. Sau đó nêu ba số: nợ ròng trên vốn chủ, chi phí lãi trên EBIT, tỷ trọng nợ ngắn hạn. Kèm hướng lãi suất liên ngân hàng và lợi suất TPCP trong 6 tháng.

## 11. Tỷ giá

Nêu giả định tỷ giá cụ thể. Ba bằng chứng: chênh lệch chi phí tài chính và chi phí lãi, tổng `EffectOfForeignExchangeDifference`, và tỷ trọng doanh thu xuất khẩu hoặc chi phí nhập khẩu (nguồn ngoài, ghi rõ). Không trích mức tỷ giá vì nguồn không có chuỗi USD/VND.

## 12. Rủi ro

Năm dòng, mỗi dòng: rủi ro, số liệu neo, ngày, và điều gì sẽ xảy ra trước.

## 13. Sự kiện sắp tới

Ba mốc gần nhất từ `pack.events`: ngày, loại, nội dung.

## 14. Khoảng trống dữ liệu

Mỗi câu trả lời `Không đủ dữ liệu` một dòng, kèm nguồn hoặc trường cần bổ sung và lệnh sẽ chạy khi có.

## Bản trình bày trực quan

Sinh kèm một tệp HTML tự chứa từ cùng bộ dữ liệu:

```bash
python3 scripts/report.py /tmp/HPG.json --out HPG.html
```

Tệp này chứa biểu đồ giá, doanh thu và lợi nhuận, dòng tiền, bản đồ định giá ngành, chỉ số ngành, bảng kiểm tra Buffett, vĩ mô, sở hữu và phụ lục endpoint. Gửi kèm báo cáo viết tay, không thay thế phần diễn giải.

## Phụ lục

Endpoint đã dùng, `fetched_at`, và mọi phép tính tự làm kèm công thức. Không có phụ lục thì báo cáo không kiểm chứng được.
