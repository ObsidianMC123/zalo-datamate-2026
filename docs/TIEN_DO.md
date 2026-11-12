# TIẾN ĐỘ — Zalo AI Challenge 2026 · DataMate

> Cập nhật lần cuối: **01/11/2026 ~20:15** (giờ VN). Mỗi lần có số mới thì **thêm dòng**, không sửa dòng cũ.
> Điểm: PA = (đúng − sai) / N → sai bị trừ, không chắc thì abstain.

## 1. Mốc thời gian

| Mốc | Ngày | Ghi chú |
|-----|------|---------|
| Dựng workspace `D:\workspacezalo` | 31/10/2026 | |
| Hôm nay | 01/11/2026 | **Đã hết 5/5 lượt nộp trong ngày** |
| Bộ đề cửa hàng MỚI | **16/11/2026** | còn 15 ngày — tool phải chạy được trên biz lạ, không hardcode id |
| Mục tiêu public | — | **PA ≥ 0.4** (hiện +0.19200, CHƯA đạt) |

## 2. Điểm PUBLIC thật (BTC chấm)

| ngày | file | trả lời/abstain | PA public |
|------|------|-----------------|-----------|
| 2026-10-31 | submissions\public_rule_gated.jsonl | 382/618 | -0.022 |
| 2026-11-01 | submissions\public_strict_v3.jsonl | 316/684 | +0.04600 |
| 2026-11-01 | submissions\public_v4.jsonl (adapter v4) | 338/662 | **+0.19200** ← TỐT NHẤT (ước ~265 đúng / 73 sai) |
| — | submissions\public_v5.jsonl (v4 + 12 câu đổi giá) | 350/650 | CHƯA NỘP |
| — | submissions\public_v6.jsonl (v5 + 100 câu mới từ canon/months, 350 câu v5 giữ nguyên) | 450/550 | CHƯA NỘP |

## 3. Điểm TRAIN (3.000 câu, scorer local xấp xỉ)

| ngày | phiên bản | đúng/sai/abstain | PA train |
|------|-----------|------------------|----------|
| 2026-10-31 | luật gốc, không guard | 1478/703/819 | +0.2583 |
| 2026-10-31 | + intent_guard v1 | 1425/385/1190 | +0.3467 |
| 2026-10-31 | + intent_guard v2 | 1425/343/1232 | +0.3607 |
| 2026-10-31 | v2 + gate 0.5, LOBO | 1353/324/1323 | +0.3430 |
| 2026-11-01 | + strict_guard v3 | 1393/260/1347 | +0.3777 |
| 2026-11-01 | adapter v4 | 1626/70/1304 | +0.5187 |
| 2026-11-01 | v5 = v4 + luật đổi giá | 1698/71/1231 | +0.5423 |
| 2026-11-01 ~20:37 | **v6 = v5 + chuẩn hoá tiếng lóng (`pipeline\canon.py`) + doanh thu nhiều tháng (`pipeline\months.py`)** | 1818/72/1110 | **+0.5820** (120 câu mới đúng / 1 câu mới sai, 0 câu cũ đổi) |

⚠️ Train cao hơn public rất nhiều (v4: +0.5187 train vs +0.19200 public) → không tin điểm train tuyệt đối.

## 4. Việc ĐÃ CHỐT / ĐÃ BỎ

- [x] Qwen3-4B SQL-vote (Kaggle V2/V3): lỗ cả khi ghép lẫn veto → **KHÔNG dùng**.
- [x] Không chạy AI/LLM local trên laptop (chỉ Colab/Kaggle).
- [x] Không lách giới hạn 5 lượt nộp/ngày (bỏ hẳn hướng `trick\nop.txt`).
- [x] Trả lời câu hỏi đề 16/11: `awnser\tuanask.txt`.

## 5. Lộ trình tiếp theo

| # | Việc | Tốn lượt nộp? | Trạng thái |
|---|------|---------------|------------|
| 1 | Kiểm 12 câu đổi giá của v5 trên train (tỉ lệ đúng vs mức hòa vốn) | Không | ✅ 01/11: train 72 đúng/1 sai (98,6%, hòa vốn 50%); 12 câu public soi tay ổn (`logs\s1_pc_*.txt`) → GIỮ |
| 2 | Tách tập kiểm tra theo cửa hàng trên train để điểm sát public hơn | Không | ✅ 01/11: KHÔNG dùng được — kể cả cửa hàng adapter v4 không đụng vẫn +0.5777; bốc 14 cửa hàng 5%=+0.4595 ≫ public +0.192 (`logs\s2_biz_split.txt`). Lệch do luật học theo câu train, không phải do cửa hàng → chỉ đo thật được bằng lượt nộp |
| 2b | Bộ nộp "bỏ 1 nhóm kind" đo điểm thật từng nhóm (`tools\make_ablation.py` → `submissions\ablation_v5\`) | Có (4 lượt) | ✅ file sẵn, chờ nộp 02/11 |
| 3 | Nhóm 72 câu doanh thu có điều kiện (qualified-revenue) | Không | ⬜ chưa làm |
| 4 | Nhóm 63 câu luật không hiểu khoảng thời gian (time-period) | Không | ⬜ chưa làm |
| 5 | 262 câu không có luật nào khớp (unhandled) — xem nhóm nào lớn nhất | Không | ⬜ chưa làm |
| 6 | Tự kiểm dữ liệu sau khi đọc file, bỏ qua cửa hàng số liệu lệch (12/14 biz customers=0, dev_009/dev_012 lines=0, dev_014 chỉ 4/63) | Không | ⬜ chưa làm |
| 7 | Build Docker lần đầu + chạy thử trên biz lạ (chuẩn bị 16/11) | Không | ⬜ chưa làm |
| 8 | Nộp `public_v5.jsonl` (hoặc bản tốt hơn đã qua bước 1–2) | Có | ⬜ chờ lượt ngày 02/11 |

## 6. Kế hoạch dùng 5 lượt nộp/ngày

- 1 lượt: bản tốt nhất hiện tại.
- 2–3 lượt: thử từng thay đổi riêng để biết cái nào ăn điểm.
- 1 lượt: dự phòng.

### Kế hoạch 02/11 (4 lượt + 1 dự phòng — lượt này dùng chung với bạn trong team)

| lượt | file | đọc điểm thế nào |
|------|------|------------------|
| 1 | `submissions\public_v5.jsonl` (350 trả lời) | (PA_v5 − 0.192) × 1000 = đúng − sai của 12 câu đổi giá |
| 2 | `submissions\ablation_v5\public_v5_minus_A_revenue.jsonl` (bỏ 90 câu `revenue`) | (PA_v5 − PA_lượt2) × 1000 = đúng − sai của nhóm A |
| 3 | `…\public_v5_minus_B_growth.jsonl` (bỏ 50 câu `growth-pct`) | tương tự nhóm B |
| 4 | `…\public_v5_minus_C_orders.jsonl` (bỏ 91 câu orders-count/average-order/cancel-rate/cancel-count) | tương tự nhóm C |
| — | nhóm D 119 câu còn lại | = PA_v5×1000 − A − B − C (không cần nộp) |

Nhóm nào đúng − sai ≤ 0 → tắt kind đó trong `config\gate.json`; nhóm nào lỗ nhiều → mổ xẻ định nghĩa (doanh thu tính đơn nào, trạng thái nào…).

## 7. Nhật ký nộp theo ngày

| ngày | lượt đã dùng | file nộp | PA |
|------|--------------|----------|----|
| 2026-11-01 | 5/5 (hết) | 1× public_v4.jsonl · 1× public_strict_v3.jsonl · 3× bài test của bạn trong team | v4 +0.19200 (tốt nhất) · v3 +0.04… · 3 bài team đều ÂM (anh báo) |

## 8. v6 (01/11/2026 ~20:37) — chuẩn hoá tiếng lóng + doanh thu nhiều tháng

Nhận xét: nhiều câu public bị abstain chỉ vì cách viết (hnay, hqua, dc, bnhiu, đh, th4/25, "trung bình 1 đơn", "từ 1/1 đến hết hnay"), không phải vì khó.

- `pipeline\canon.py`: chuẩn hoá câu hỏi. **Chỉ chạy khi câu gốc abstain** → 350 câu v5 giữ nguyên 100%. Tắt: `set DATAMATE_CANON=0`.
  Chặn thêm: câu canon ra số 0; câu có khách/nhóm/ca/nhân viên/kênh/ngưỡng mà luật trả số toàn shop; "bình quân/giá trị" mà luật đếm đơn.
- `pipeline\months.py`: doanh thu nhiều tháng theo rulebook — `m6-list` (lần lượt từng tháng → list), `m6-best-month` (tháng nào cao nhất → "YYYY-MM"), `m6-increasing` (tăng liên tục → boolean). `m6-growth` (so tháng trước, không có %) **TẮT trong gate** vì rulebook nói ra số, còn train lại cho %, chưa có câu train để kiểm. Tắt cả module: `set DATAMATE_MONTHS=0`.
- `config\gate.json` thêm 4 kind m6 (bản cũ `gate.json.bak_v5`); `pipeline\common.py` bản cũ `common.py.bak_v5`.
- Train: 1818 đúng / 72 sai / 1110 abstain, PA +0.5820 (v5 +0.5423). Câu mới: 120 đúng / 1 sai (`logs\s8_cmp_v5_v6.txt`).
- Public: `submissions\public_v6.jsonl` 450 trả lời (+100 câu: average-order 24, orders-count 20, m6-list 14, revenue 13, m6-best-month 11, best-revenue-day 5, m6-increasing 5, khác 8). Danh sách từng câu: `logs\s9_cmp_public_v5_v6.txt`.
- Chạy lại toàn bộ: `tools\run_v6_all.bat`.

### Kế hoạch nộp 02/11 (sửa lại, vẫn 4 lượt + 1 dự phòng)

| lượt | file | đọc điểm |
|---|---|---|
| 1 | `submissions\public_v6.jsonl` | điểm bài tốt nhất mới |
| 2 | `submissions\public_v5.jsonl` | (PA_v6 − PA_v5)×1000 = đúng − sai của 100 câu mới v6; (PA_v5 − 0.192)×1000 = 12 câu đổi giá |
| 3 | `submissions\ablation_v5\public_v5_minus_A_revenue.jsonl` | (PA_v5 − PA_lượt3)×1000 = nhóm A doanh thu |
| 4 | `submissions\ablation_v5\public_v5_minus_C_orders.jsonl` | nhóm C số đơn / TB đơn / huỷ |
| 5 | dự phòng (hoặc `…minus_B_growth.jsonl`) | |

Ước lượng thật thà: nếu 100 câu mới đúng cỡ 78% như các câu v4 trên public thì v6 ≈ +0.25; mục tiêu 0.8 cần (đúng − sai) ≥ 800/1000, tức gần như trả lời hết với độ chính xác ~90% → còn rất xa, phải mở thêm nhiều loại câu chứ không chỉ chỉnh luật.

## 9. v7 (01/11/2026, giờ VN ~20:45–21:45) — việc 5 + việc 7

### Việc 5 — nhóm câu "unhandled": ✅ làm được phần nằm trong schema

Đếm lại theo v6: public còn **215** câu `unhandled` (không phải 262 như audit v4, vì v6 đã ăn bớt). Phần lớn là nghiệp vụ **không có trong schema chuẩn hoá** (nhập hàng/NCC, nhân viên, thợ/phiếu sửa xe dev_012, máy cũ/trả góp/bảo hành dev_011+dev_014, tuổi nợ, giao hàng, hoạt chất thuốc) → muốn ăn phải mở rộng adapter, chưa làm. Phần nằm trong schema thì làm ở `pipeline\extra.py` (chỉ chạy khi v6 abstain, tắt: `set DATAMATE_EXTRA=0`):

| kind mới | ví dụ câu | định nghĩa | train (chỉ câu v6 abstain) | public thêm |
|---|---|---|---|---|
| sửa lỗi gõ telex rồi chạy lại luật cũ (`typo|`) | "soos bill hqua", "tieenf", "dduwowcj", "cuwar hang" | `config\vocab.txt` (từ ≥5 lần trong câu train) | 26 đúng / 0 sai | 0 |
| `x-revenue` | "th12 2025 tiệm bán dc tổng cộng bnhiu tiền" | SUM(revenue) đơn valid | 73 / 0 | 9 |
| `x-unit-qty` | "tuần này quán bán dc bnhiu dĩa", "may ly size M cộng tất cả các món" | SUM(quantity) theo đơn vị (+ size) | 21 / 0 (chặn đơn vị có quy đổi thùng/lốc: lon, cây, m3) | 6 |
| `x-top-spender(s)` | "khách nào chi nhiều tiền nhất", "3 khách có tổng tiền mua cao nhất" | SUM(revenue) theo khách, bỏ khách lẻ, hoà → abstain | 11/0 + 5/0 | 1 |
| `x-cust-min-orders` | "bao nhiêu khách mua từ 4 đơn trở lên" | số khách có ≥N đơn (kể cả "đã mua N đơn"), kết quả 0 → abstain | 5 / 0 | 11 |
| TẮT: `x-prod-min-orders`, `x-top-product(s)` | "mấy mặt hàng có mặt ở ≥N đơn", "hàng nào chạy nhất" | chưa khớp định nghĩa gold | 6/5, ≤2/3 | 0 |

Quy tắc an toàn: câu phải khớp "ngữ pháp chặt" — bỏ cụm thời gian + từ đệm mà còn sót từ lạ (tên hàng, nhóm, khách, NV…) là abstain; kỳ phải nằm trọn trong khoảng ngày có dữ liệu.

**Số đo** (`tools\run_v7_all.bat`, so sánh `logs\s8_cmp_v6_v7.txt`, `logs\s13_cmp_public_v6_v7.txt`):

| ngày | phiên bản | train đúng/sai/abstain (eval_biz, KHÔNG gate) | PA train | PA train SAU gate (`tools\s17_gated_train_pa.py`) | public trả lời |
|---|---|---|---|---|---|
| 2026-11-01 | v6 | 1818/72/1110 | +0.5820 | **+0.5663** | 450 |
| 2026-11-01 | **v7** = v6 + extra.py | 1958/72/970 | +0.6287 | **+0.6180** | **477** (+27, 0 câu cũ đổi) |
| 2026-11-01 | v7b = v7 + mở gate 4 kind | — | — | +0.6290 | 503 (+26) |

- Train: 140 câu mới đúng / **0 câu mới sai** / 0 câu cũ đổi.
- ⚠️ Phát hiện: `eval_biz.py` chấm **không qua gate** → các PA train cũ hơi thổi phồng (v6 thật ra +0.5663). Từ nay đọc cột "sau gate".
- v7b: gate cũ chặn `customer-repeat-rate` (14/0), `most-frequent-customer` (10/0), `payment-share` (5/0), `sales-channel-revenue` (4/0) theo số đo CŨ; cache mới thì 0 sai → mở thử ở `config\gate_v7b.json`, file `submissions\public_v7b.jsonl` (sinh bằng `tools\make_v7b.py`). Rủi ro: ý câu % vs đếm số khách (17 câu customer-repeat-rate đều có dấu % trong câu gốc).

### Việc 7 — Docker: ⚠️ máy anh KHÔNG có Docker → chưa build thật, đã giả lập

- `tools\s14_docker_check.py`: 33 file .py parse được với **Python 3.11** (image `python:3.11-slim`), thư viện ngoài khi chạy chỉ cần `openpyxl` (đã ghim `==3.1.5` = bản trên máy), `config\gate.json` + `config\vocab.txt` có đủ.
- `tools\s15_docker_sim.py`: chép đúng các thư mục Dockerfile COPY sang `D:\_dockersim_zalo\app`, đổi tên 4 cửa hàng train (biz_104/118/124/128 → store_x01..x04), cache mới tinh, chạy như `predict.sh`. Kết quả: exit 0, **135,0s / 473 câu** (đọc Excel lại từ đầu), 473 dòng, id không trùng, type hợp lệ, PA **+0.5074**; khác chạy thường đúng **6 câu và cả 6 chỉ do gate** (eval_biz không gate) → **không phụ thuộc id cửa hàng**. Cửa hàng rỗng (biz_124 → orders=0) không sập, abstain hết.
- Dockerfile: ghim openpyxl, thêm `sed` bỏ CR cho `predict.sh`, ghi lệnh build/run; thêm `.dockerignore` (bỏ cache/, colab/, models/…). Bản cũ: `docker\Dockerfile.bak_v6`.
- **Còn thiếu:** build + chạy image thật (cần cài Docker Desktop hoặc build trên máy khác/CI), và đối chiếu cấu trúc `/data` với Docker guideline chính thức của BTC.

### Kế hoạch nộp 02/11 (sửa lần 3)

| lượt | file | đọc điểm |
|---|---|---|
| 1 | `submissions\public_v7.jsonl` (477) | bài tốt nhất mới |
| 2 | `submissions\public_v6.jsonl` (450) | (PA_v7 − PA_v6)×1000 = đúng − sai của 27 câu v7 |
| 3 | `submissions\public_v7b.jsonl` (503) | (PA_v7b − PA_v7)×1000 = 26 câu mở gate |
| 4 | `submissions\public_v5.jsonl` (350) | 100 câu v6 |
| 5 | dự phòng / `ablation_v5\…minus_A_revenue.jsonl` | |


## 10. v8 (01/11/2026 tối, giờ máy ~21:40–22:10) — việc 3 + việc 4 + việc 6 + mở rộng đọc dữ liệu (Docker dời sang 02/11)

Cập nhật lộ trình mục 5: việc 3 ✅, việc 4 ✅ (phần có định nghĩa rõ), việc 5 ✅ (mục 9), việc 6 ✅ (lớp kiểm tra), việc 7 ⏸ Docker dời 02/11.

Code mới (chỉ chạy khi v7 abstain → **0 câu cũ đổi**; tắt hết: `set DATAMATE_V8=0`, chỉ tắt kiểm sức khoẻ: `set DATAMATE_HEALTH=0`):
- `pipeline\extra2.py`: nhóm hàng theo DANH MỤC đọc thêm từ file gốc (`Nhóm hàng hóa`, `Nhóm hàng(3 Cấp)`, `Nhóm`, `Danh mục`, `Phân loại`, `Loại`, sheet `Ghi tắt`), nối dòng hàng theo **tên** khi `sku` trống; đơn/ngày có doanh thu ≥ X (`3tr7`, `11 củ`, `40 000 đồng`); dịp Tết theo `calendar.csv` (23 Chạp → hết mùng 10 Giêng); tiếng địa phương (`bữa ni`, `tuần ni`, `tháng ba`, `đầu năm tới chừ`) rồi chạy lại v7 (bỏ câu so sánh vì gold là %).
- `pipeline\service.py` (việc 4, adapter): sổ dịch vụ có cột **Thợ** (dev_012 sửa xe) + `DanhSachTho.xlsx`; tên gọi `A.Đức/a Đức/Đức` → họ tên đầy đủ; tự đối chiếu số phiếu + tổng tiền với bảng orders (lệch >1% → không trả lời).
- Việc 6 (`extra2.health_veto`): kind dùng dòng hàng mà biz không có dòng hàng / <95% đơn có dòng / doanh thu lệch tổng dòng >1% → abstain; kind dùng khách mà không đơn nào ghi khách → abstain. Trên dữ liệu hiện tại: chặn **0** câu train, **0** câu public (là lớp an toàn cho bộ đề 16/11). Nhóm hàng: dòng hàng map được nhóm phải ≥98% tiền trong kỳ.
- `pipeline\common.py` (bản cũ `common.py.bak_v7`), `config\gate.json` thêm 10 kind `y-*` (bản cũ `gate.json.bak_v7`), `config\gate_v8b.json` = gate v8 + 9 kind `z-*`.
- Phát hiện khi soát (`logs\s24_health_public.txt`): 9/14 biz public adapter KHÔNG đọc danh mục (products=0) dù file có (dev_003 `BanHang_HangHoa`, dev_005 `DanhSachSanPham`, dev_007 `danh_muc_hang.csv`, dev_008 `DanhMucHang`, dev_013 `QuanLy[DanhMuc]`); extra2 đọc bù, map được 100% tiền dòng hàng ở 001/003/005/006/007/008/010/013.

| ngày | phiên bản | train đúng/sai/abstain (không gate) | PA train SAU gate | public trả lời |
|---|---|---|---|---|
| 2026-11-01 ~22:05 | **v8** (`tools\run_v8_all.bat`) | 2035/73/892 (+77 đúng, +1 sai, 0 câu cũ đổi) | **+0.6433** (v7 +0.6180) | **514** (+37 so v7, 0 câu cũ đổi) |
| 2026-11-01 ~22:10 | v8b = v8 + mở gate `z-*` (`config\gate_v8b.json`) | — (train không có câu sửa xe) | — | 528 (+14) |

Câu mới trên train theo kind (`logs\s26_v8_train.txt`, `logs\s8_cmp_v7_v8.txt`): y-group-share 41/0, y-group-revenue 21/0, y-orders-min-rev 7/1 (sai: biz_112 2325 vs gold 2345, chưa rõ định nghĩa), y-days-min-rev 4/0, y-tet-yoy-pct 2/0, y-tet-vs-before-pct 1/0, y-tet-top-product 1/0.
Public +37 (`logs\s13_cmp_public_v7_v8.txt`): y-group-share 9, y-group-revenue 6, y-orders-min-rev 5, y-days-min-rev 4, y-tet-top-product 3, y-tet-vs-before-pct 3, y-tet-revenue 2, tiếng địa phương 5 (revenue 2, orders-count 1, cancel-count 1, top-customer 1).
v8b +14 (`logs\s13_cmp_public_v8_v8b.txt`): đếm phiếu, phiếu bảo hành, thợ nhiều phiếu/nhiều tiền/hoa hồng cao nhất, tiền/phiếu/hoa hồng của 1 thợ, bình quân 1 phiếu có thu tiền — **không có gold train**, định nghĩa theo README dev_012.

Chưa làm (để sau): máy cũ/trả góp/bảo hành/IMEI (dev_011, dev_014), nhập hàng/NCC, tuổi nợ, hạn dùng lô thuốc, khách nhóm thân thiết ở biz không có bảng khách, bảng hoa hồng dạng table, thợ gọi thiếu họ ("thợ loan đạt").

### Kế hoạch nộp 02/11 (sửa lần 4 — thay mục 9)

| lượt | file | đọc điểm |
|---|---|---|
| 1 | `submissions\public_v8.jsonl` (514) | bài tốt nhất mới |
| 2 | `submissions\public_v7.jsonl` (477) | (PA_v8 − PA_v7)×1000 = đúng − sai của 37 câu v8 |
| 3 | `submissions\public_v8b.jsonl` (528) | (PA_v8b − PA_v8)×1000 = 14 câu sửa xe `z-*` |
| 4 | `submissions\public_v6.jsonl` (450) | (PA_v7 − PA_v6)×1000 = 27 câu v7 |
| 5 | `submissions\public_v7b.jsonl` (503) hoặc dự phòng | 26 câu mở gate v7b |

## 11. 01/11/2026 ~23h — anh "theo em, build": việc #1 (Docker sim v8) + #2 (bản bỏ top-products)

Không sửa code dự án. Script mới: `tools\s28_docker_sim_v8.py` (bản sao s15, so với `logs\v8_train.jsonl`, chụp ảnh /data trước-sau, tuỳ chọn `--no-calendar`), `tools\run_s28.bat`, log `logs\s28_docker_sim_v8.log`.

| lần | biz (đổi tên store_x..) | calendar.csv | câu | exit | thời gian | đúng/sai/abstain | PA | khác chạy thường | /data bị ghi |
|---|---|---|---|---|---|---|---|---|---|
| A | biz_104,118,124,128 (giống s15 v7) | có | 473 | 0 | 201,2s (v7: 135,0s) | 259/9/205 | +0.5285 (v7: +0.5074) | 6, cả 6 do gate | 0 |
| B | biz_112,116,109,122,130 (nhiều câu y-*) | có | 590 | 0 | 294,7s | 408/23/159 | +0.6525 | 5, cả 5 do gate | 0 |
| C | như B | KHÔNG | 590 | 0 | 293,9s | 407/23/160 | +0.6508 | 5 do gate + 1 câu y-tet-yoy-pct thành abstain | 0 |

- Cả 3 lần: 0 Traceback, số dòng = số câu, id không trùng, không có type lạ. Thiếu calendar.csv thì chỉ câu Tết bỏ qua, không sập.
- Cần để ý: A chậm hơn v7 ~49% (201,2s so với 135,0s). Biz rỗng biz_124 mất 74,4s để dựng DB. Chưa đo nguyên nhân; lúc chạy A máy có chạy thêm vài lệnh nhẹ.

Việc #2: `tools\make_v8_minus_top.py` → `submissions\ablation_v8\public_v8_minus_top_products.jsonl`: bỏ 16 câu kind `top-products` (giữ 3 câu `y-tet-top-product`), còn 498 trả lời; 1000 dòng, 1000 id, 16 dòng đổi đều thành abstain; checkpoint khớp 514/514 đáp án v8. Điểm thật nhóm = (PA_v8 − PA_v8_bo_top)×1000. Đề xuất dùng cho lượt 5 ngày 02/11 thay v7b.

## 12. 02/11/2026 — điểm public v8 (anh báo)

| ngày | file | trả lời/abstain | PA public |
|------|------|-----------------|-----------|
| 2026-11-02 | submissions\public_v8.jsonl | 514/486 | **+0.298** ← TỐT NHẤT (ước ~406 đúng / 108 sai, precision ~79%) |

- v5→v8 không đổi câu nào của v4 → 176 câu thêm từ v5..v8: đúng − sai = (0.298 − 0.192)×1000 = 106 → ước ~141 đúng / 35 sai (~80%). Các luật mới đều có lãi.
- Còn cách mục tiêu 0.4 khoảng 102 điểm (đúng − sai). 486 câu public đang abstain.
- SLM: Qwen3-4B đã thử (Kaggle V2/V3) — ghép lỗ (net −85..−21), veto net −145 trên train → vẫn KHÔNG dùng. Nếu thử lại thì chỉ dùng để viết lại câu tiếng lóng thành câu chuẩn cho luật tính (model không ra đáp án), chạy trên Kaggle, đo qua gate trên train trước khi nộp.

## 13. 02/11/2026 13:20 — v9 xong (CHƯA nộp)

| ngày | file | trả lời/abstain | PA train (gated) | PA public |
|------|------|-----------------|------------------|-----------|
| 2026-11-02 | submissions\public_v9.jsonl | 581/419 | **+0.7177** (v8: +0.6433) | chưa nộp |

- v9 = v8 + `pipeline\extra3.py` + `pipeline\sidecols.py` (chỉ chạy khi v8 abstain; tắt `DATAMATE_V9=0`; bản cũ `common.py.bak_v8`, `gate.json.bak_v8`).
- Train: 223 câu abstain → đúng, 0 câu mới sai, 0 câu cũ bị đổi (`logs\s8_cmp_v8_v9.txt`). w-mtd-growth 54, w-drug-active 40, w-shift-rev 37, w-shift-pct-rev 15, w-drug-otc 15, w-shift-ord 14, w-drug-rx-pct 14, w-shift-pct-ord 9, w-drug-rx 8, w-emp-revenue 7, w-unanswerable 6, w-emp-top 3, w-avg-order 1.
- Train gated: correct 2222 / abstain 709 / wrong 69 (`logs\s17_v9_gated.txt`).
- Public: 514 → 581 trả lời, 0 câu cũ đổi/bỏ, 67 câu mới (`logs\s13_cmp_public_v8_v9.txt`): w-mtd-growth 14, w-unanswerable 8, w-emp-revenue 8, w-shift-pct-ord 6, w-shift-pct-rev 5, w-drug-rx-pct 4, w-shift-rev 4, w-drug-rx 4, w-drug-active 4, w-drug-otc 3, w-shift-ord 3, w-avg-order 3, w-emp-top 1.
- Nộp v9 1 lượt: (PA_v9 − 0.298)×1000 = đúng − sai của 67 câu mới.

## 14. 02/11/2026 14:04 — v10 xong (CHƯA nộp)

| ngày | file | trả lời/abstain | train v10 mới (chỉ câu v9 abstain) | PA train gated (ước) |
|------|------|-----------------|------------------------------------|----------------------|
| 2026-11-02 | submissions\public_v10.jsonl | 616/384 (v9 581 + 35) | 164 đúng / 0 sai | ~+0.7723 ((2222+164−69)/3000) |

- Module mới (chỉ chạy khi v9 abstain, tắt: `DATAMATE_V10=0`): `pipeline\v10.py` gom `imports.py` (nhập hàng/NCC), `debt.py` (công nợ), `profit.py` (lãi gộp).
- Train theo kind: import-avgprice 48, import-total 40, debt-top 16, debt-flow2 11, debt-repay 11, debt-total 11, debt-count 10, import-top-ncc 7, debt-older 6, debt-aging 4 — tất cả 0 sai, gate mở hết.
- 35 câu public thêm: debt-count 6, import-total 5, debt-older 5, debt-aging 4, debt-repay 4, debt-top 4, debt-flow2 3, import-top-ncc 3, debt-total 1.
- Lãi gộp (`profit.py`): bản đầu sai 2/2 ở biz_106 (dùng cột "giá vốn" hiện tại) → sửa chỉ nhận cột giá vốn LÚC BÁN; lần chạy cuối không ra câu nào.
- Backup: `common.py.bak_v9`, `gate.json.bak_v9`. Chạy lại: `tools\run_v10.bat`.

## 15. 02/11/2026 16:50 — v11 xong (CHƯA nộp)

| ngày | file | trả lời/abstain | train v11 (gated) | ghi chú |
|------|------|-----------------|-------------------|---------|
| 2026-11-02 | submissions\public_v11.jsonl | 621/379 | **+0.7760** (2397 đúng / 534 abstain / 69 sai) | v10 616 + 5 câu lãi gộp dev_006 |
| 2026-11-02 | submissions\public_v11b.jsonl | 697/303 | không đo được (train không có cửa hàng sửa xe/điện thoại) | v11 + 76 câu r-*/p-* mở bằng config\gate_v11b.json |

- Train chưa gate: 2433 đúng / 73 sai / 494 abstain, PA +0.7867 (`logs\v11_train.log`). So v9: 175 câu abstain → đúng, 0 câu mới sai, 0 câu cũ đổi (`logs\s8_cmp_v9_v11.txt`); g-gp-total 6, g-gp-top 5 đúng/0 sai.
- Sửa `datamate\solver.py` ("Khách trả"/"khách mang trả" = đơn trả hàng) KHÔNG đụng câu train nào (train không có trạng thái này) → train không kiểm được 63 câu public đổi đáp án.
- Kiểm chứng riêng dev_003 (`tools\s80_verify_return.py`, `tools\s81_return_align.py`, log `logs\s80_*.txt`, `logs\s81_*.txt`): đơn theo trạng thái: Xong 61254, Đã hủy đơn 1296, Khách trả 261, Đang vận chuyển 28. BaoCaoCa có cột "Tiền mặt hoàn khách" tổng 10473500 ở 234 ca; đơn "Khách trả" trả tiền mặt 127 đơn, tổng 9018000. Hoàn tiền rơi vào vài ngày SAU ngày đặt các đơn "Khách trả", số tiền thường nhỏ hơn đơn (trả một phần). Ngoài "Khách trả" không có trạng thái nào khác chỉ đơn trả → "Khách trả" = đơn trả hàng, khớp rulebook §1 (trả một phần vẫn bỏ cả đơn). Giữ sửa đổi này.
- Gate train vẫn chặn (0 sai, như v9): customer-repeat-rate 14, most-frequent-customer 10, payment-share 5, sales-channel-revenue 4, base-unit-quantity 2 (đã thử ở v7b, rủi ro ý câu %).
- Khuyến nghị nộp: **v11** (621). v11b chỉ nộp khi chấp nhận rủi ro 76 câu chưa có số đo train.

## 16. 02/11/2026 18:20 — bản phụ v11k + giả lập Docker v11 (CHƯA nộp)

| ngày | file | trả lời/abstain | ghi chú |
|------|------|-----------------|---------|
| 2026-11-02 | submissions\public_v11k.jsonl | 621/379 | = v11 nhưng `DATAMATE_KHACHTRA=0` (xử lý "Khách trả" như v10). So v10: 0 câu cũ đổi, +5 câu lãi gộp. So v11: 63 câu đổi đáp án, 0 bỏ, 0 mới (`logs\s13_cmp_public_v11k_v11.txt`) |

- Nộp cả v11 và v11k: (PA_v11 − PA_v11k)×1000 = lời/lỗ của 63 câu "Khách trả".
- `datamate\solver.py`: thêm công tắc `DATAMATE_KHACHTRA` (mặc định 1 = như v11). Backup `solver.py.bak_v11`.
- Giả lập Docker v11 (`tools\s80_docker_sim_v11.py`, log `logs\s82_docker_sim_v11.log`): cả 4 lần exit 0, 0 Traceback, /data không bị ghi, số dòng/id khớp.

| lần | biz | câu | thời gian | đúng/abstain/sai | PA | khác chạy thường |
|-----|-----|-----|-----------|------------------|----|------------------|
| A | 104,118,124,128 (calendar) | 473 | 276.5s | 299/165/9 | +0.6131 | do gate 6 |
| B | 112,116,109,122,130 (calendar) | 590 | 457.1s (v8: 294,7s) | 481/86/23 | +0.7763 | do gate 5 |
| C | như B, KHÔNG calendar | 590 | 462.1s | 480/87/23 | +0.7746 | do gate 5, khác thật 1 (y-tet-yoy-pct → abstain) |
| D | 123,119,106,120,105 (calendar) | 592 | 615.3s | 495/87/10 | +0.8193 | do gate 6 |

- Lưu ý: v11 chậm hơn v8 ~55% trên cùng bộ B (457,1s so với 294,7s).

## 17. 02/11/2026 tối — điểm public v11

| ngày | file | trả lời/abstain | PA public |
|------|------|-----------------|-----------|
| 2026-11-02 | submissions\public_v11.jsonl | 621/379 | **+0.47900** (anh báo) |

- Suy ra: đúng − sai = 479, đúng + sai = 621 → ~550 đúng / 71 sai (precision ~88,6%). BÀI TỐT NHẤT (v8 +0.298).
- So v8: +181 = 107 câu mới (v9..v11) + 63 câu "Khách trả" đổi. 107 câu mới góp tối đa +107 → sửa "Khách trả" góp ≥ +74 (≥37 câu sai→đúng); 107 câu mới góp ≥ +55.
- Mục tiêu 0.8: còn thiếu 321 (đúng−sai), trong 379 abstain + 71 sai.
- Đề xuất: bỏ v11k (sửa "Khách trả" chắc chắn có lời); lượt sau nộp v11b (697) → (PA_v11b − 0.479)×1000 = đúng−sai của 76 câu sửa xe/điện thoại.
