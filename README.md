# Zalo AI Challenge 2026 — DataMate (workspace của nhóm)

## 1. Đề bài nói gì (đọc 2 phút)
- Mỗi câu hỏi gồm: `business_id` (thư mục dữ liệu .xlsx/.csv/.sqlite + README của 1 cửa hàng), câu hỏi tiếng Việt "đời thường"
  (không dấu, viết tắt, teencode), và `as_of_date` = "hôm nay" để hiểu "hôm qua / tháng này / tuần rồi".
- Phải trả về 1 dòng JSON: `{"id":..., "type": number|percent|string|date|boolean|list|table|unanswerable|abstain, "answer": ...}`.
- Điểm: **PA = (đúng − sai) / N**. Trả lời sai **bị trừ 1**, `abstain` = 0. ⇒ Không chắc thì **abstain**.
- Luật nghiệp vụ (doanh thu là gì, đơn huỷ, tuần bắt đầu thứ 2, Tết âm lịch...) nằm trong `rulebook.md` của **từng split**
  — public/private có thể khác train.
- Vòng public: nộp `submission.jsonl` lên web. Vòng cuối: nộp **Docker image** có `predict.sh` đọc `/data`, ghi
  `/result/submission.jsonl` + log từng câu `/result/logs/`; chạy **offline**, tổng tham số mọi model ≤ **15 tỷ**,
  weights công bố trước **01/10/2026**, cấm hard-code theo id câu hỏi/doanh nghiệp, cấm dùng test để train.

## 2. Kiến trúc (vì sao không "quăng hết cho LLM")
```
file Excel/CSV/SQLite ──(datamate/solver.py)──> SQLite chuẩn hoá (cache/)
câu hỏi + as_of_date ──(datamate/datamate_rule_planner.py)──> SQL chỉ-đọc ──> con số
                                     │ nếu luật không hiểu câu hỏi
                                     └─> [Colab T4] Qwen3-4B 4-bit viết lại câu hỏi cho chuẩn ──> lại qua luật
GATE (config/gate.json): chỉ loại câu (kind) nào đúng ≥ 80% trên train mới được trả lời, còn lại abstain.
```
LLM 4B tự viết SQL thì sai nhiều (thử 14 câu: 4 đúng / 3 sai / 7 hỏng). Dùng nó để **chuẩn hoá tiếng Việt** an toàn hơn.

## 3. Chạy
| Việc | Lệnh | Máy |
|---|---|---|
| Chấm train + sinh gate + dự đoán public + đóng gói Colab | `RUN_ALL.bat` | laptop (CPU) |
| Qwen3-4B chuẩn hoá câu khó | upload `colab\zalo_colab_bundle.zip` lên `MyDrive/zalo/`, mở `colab\DataMate_Qwen3_T4.ipynb` trên Colab (T4), Run all | Colab |
| Ghép kết quả Qwen | tải `qwen_extra_public.jsonl` về `submissions\`, chạy `FINAL_MERGE.bat` | laptop |
| Nộp public | upload `submissions\public_rule_gated.jsonl` (hoặc `..._qwen.jsonl` nếu Bước 1 Colab cho thấy Qwen an toàn) | web BTC |

Đường dẫn dữ liệu mặc định: `C:\Users\PC\Downloads\train\train`, `C:\Users\PC\Downloads\public_test\public_test` (sửa ở đầu `RUN_ALL.bat`).

## 4. Thư mục
- `datamate/` — code đọc dữ liệu + luật sinh SQL (kế thừa từ `Downloads\datamate_solver`).
- `pipeline/common.py` — chuẩn hoá DB, `predict_one`, bộ chấm điểm local (xấp xỉ luật BTC).
- `pipeline/evaluate_train.py` — PA trên 3.000 câu train, thống kê theo kind, sinh `config/gate.json`.
- `pipeline/predict.py` — sinh submission cho split bất kỳ (có checkpoint, `--fresh` để chạy lại từ đầu).
- `pipeline/qwen_rewrite.py` — phần Qwen chạy trên Colab.
- `docker/` — `Dockerfile` + `predict.sh` nháp cho vòng cuối.
- `logs/train_eval_details.jsonl` — từng câu train: đúng/sai, kind, dự đoán vs đáp án → chỗ để tìm lỗi mà sửa luật.

## 4b. Kết quả đo 31/10/2026 (scorer local, xấp xỉ luật BTC)
| Phiên bản | Train 3.000 câu: đúng / sai / abstain | PA |
|---|---|---|
| Luật gốc (code cũ) | 1478 / 703 / 819 | +0.2583 |
| + intent_guard (chặn câu luật hiểu nhầm ý) | 1425 / 343 / 1232 | +0.3607 |
| + gate 0.5, đo trung thực leave-one-business-out | 1353 / 324 / 1323 | +0.3430 |

Public: `submissions\public_rule_gated.jsonl` — 1.000 dòng, trả lời 382, abstain 618 (**chưa có điểm thật**, phải nộp mới biết).
Doanh nghiệp train PA âm: biz_107, biz_113, biz_117, biz_118, biz_123, biz_130 → adapter đọc dữ liệu sai; biz_124, biz_126 đọc ra 0 đơn.

## 5. Việc tiếp theo (theo thứ tự lời nhất)
1. Mở `logs/train_eval_details.jsonl`, lọc `status=wrong` theo kind có nhiều câu nhất → sửa luật → chạy lại `RUN_ALL.bat`.
2. Doanh nghiệp có PA âm / gần 0 (xem `logs/train_eval.log`) thường là **adapter đọc Excel sai** (ngành mới: nhà thuốc, sửa xe, vật liệu...) → viết adapter.
3. Đọc `rulebook.md` của public để sửa luật khác train (khách trung thành, khách sộp, mặt hàng ưa chuộng...).
4. Chỉ dùng lượt nộp public khi gate/Qwen đã được đo trên train; mỗi ngày tối đa vài lượt.
