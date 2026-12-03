# CSE631 Đề tài 04 — Ưu tiên kiểm soát và làm sạch dữ liệu trong Lakehouse theo nguồn gốc và tác động đến chất lượng phân tích

**Học phần:** CSE631, Cao học Công nghệ thông tin — **GVHD:** TS. Nguyễn Khắc Chiến
**Đề tài 04:** *Lineage-and Impact-Aware Data Quality Prioritization in Lakehouse Pipelines*
**Sản phẩm:** code demo cho **bài tập lớn** (báo cáo 12–20 trang, code demo, 1 dữ liệu, ≥2 baseline).
Đây là bản demo, không phải kết quả luận văn hay bản thảo công bố.

## 1. Bài toán

Kho dữ liệu tiếp nhận nhiều nguồn nhưng làm sạch đồng loạt tốn chi phí.
Một lỗi ở upstream có thể ảnh hưởng nhiều dashboard. Với đồ thị lineage
G=(V,E), tập lỗi q_v và mức sử dụng h_v của báo cáo downstream, và ngân
sách kiểm tra B, chọn tập điểm kiểm soát / bản ghi cần làm sạch để giảm
sai số phân tích downstream kỳ vọng, có tính chi phí và độ không chắc chắn.

## 2. Công thức chính thức (Mục 3.6 hướng dẫn)

```
impact(v)   = Σ_{k downstream(v)} w_k · influence(v, k)
priority(v) = P(error_v) × impact(v) × confidence(v) / cost_check(v)
Tối đa hoá Σ gain_v · x_v  với Σ cost_v · x_v ≤ B,  x_v ∈ {0,1}
```

Đơn vị và nguồn (ghi rõ theo hướng dẫn; mọi trọng số/chi phí là **giả định
thí nghiệm**, xem `configs/pipeline.yaml`):

| Ký hiệu | Ý nghĩa | Đơn vị / nguồn |
|---|---|---|
| P(error_v) | Tỉ lệ bản ghi vi phạm quy tắc tại nút v | [0,1], đo từ dữ liệu bằng 10 quy tắc |
| w_k | Trọng số KPI (count 0,30; sum fare 0,40; avg duration 0,30; tổng = 1) | giả định thí nghiệm |
| influence(v,k) | 1 nếu cột của v nuôi KPI k qua lineage, 0 nếu không | lineage mức cột, `src/lineage.py` |
| confidence(v) | 1 − 1/√n_v, n_v = số bản ghi đã kiểm tra tại v | [0,1] |
| cost_check(v) | Chi phí kiểm tra (fare 1,0; timestamps 1,2; location 0,8, …) | đơn vị chi phí / 1.000 bản ghi, giả định |
| gain_v | Lợi ích kỳ vọng khi làm sạch v | = P(error_v) × impact(v) × số bản ghi bị ảnh hưởng |

**Không cộng tính khi lineage chồng lặp:** nếu các nhánh lineage chồng lặp,
gain không cộng dồn — thuật toán greedy trừ phần bản ghi đã được bao phủ
bởi nút đã chọn (`src/priority.py: dedup_gain`, và ở cấp bản ghi mỗi nút
chỉ tính một lần dù bản ghi vi phạm nhiều quy tắc của nút đó).

## 3. Ví dụ tính tay bắt buộc (Mục 4 hướng dẫn)

Đầu vào: 3 nguồn A → Dashboard X, Y và B → Dashboard Z.
Giả định: trọng số X=3, Y=2, Z=1; tỉ lệ lỗi A=5%, B=9%; điểm ưu tiên
tuyến tính = tỉ lệ lỗi × tổng trọng số ảnh hưởng.

| Nguồn | Tỉ lệ lỗi | Ảnh hưởng | Tính tay | Điểm ưu tiên |
|---|---|---|---|---|
| A | 0,05 | X (3), Y (2) | 0,05 × (3+2) | **0,25** |
| B | 0,09 | Z (1) | 0,09 × 1 | **0,09** |

=> Ưu tiên **A** dù tỉ lệ lỗi thấp hơn (0,25 > 0,09).
**Cảnh báo:** cách tính này chỉ là **heuristic**; cần kiểm tra có tương
quan giữa lỗi và sai số dashboard hay không. Unit test tái hiện kết quả:
`tests/test_hand_example.py` (`python -m unittest discover -s tests -v`).

## 4. Câu hỏi nghiên cứu RQ1–RQ3 (chỉ RQ1–RQ3, không có RQ4)

| RQ | Câu hỏi | Dữ liệu | Baseline | Chỉ số | Phân tích (và điều gì làm kết luận thay đổi) |
|---|---|---|---|---|---|
| RQ1 | Điểm ưu tiên theo tác động downstream có giảm sai số phân tích nhanh hơn chỉ ưu tiên tỷ lệ lỗi? | NYC TLC 2025-01, inject 1/5/10% | Random, Highest-error-rate, Frequency, Proposed | MAPE 3 KPI, precision rule, false reject, theo B=1/5/10/20% | So sánh đường MAPE–budget; nếu Proposed không hơn Error-rate thì bác bỏ giả thuyết — xem §8. |
| RQ2 | Mức đầy đủ lineage làm kết quả thay đổi thế nào? | Như RQ1 | Proposed đầy đủ vs ablation no_lineage (impact=1), no_kpi_weight, no_confidence | MAPE, lineage coverage | Ablation từng thành phần; nếu bỏ lineage mà MAPE không đổi thì lineage không đóng góp trong thiết lập này. |
| RQ3 | Cơ chế ước lượng tác động hoạt động ra sao khi lỗi tập trung theo nhóm/thời gian? | Inject uniform vs time_cluster (tuần 8–14) vs group_cluster (3 zone đông nhất) | Cùng 4 chính sách, so sánh theo phân bố | MAPE, precision theo phân bố | Nếu lỗi tập trung mà Proposed không hơn Random thì cơ chế ước lượng tác động chưa đủ. |

**Không gán sẵn đáp án có lợi cho phương pháp đề xuất** (Mục 2.2 hướng dẫn):
bảng trên chỉ nêu cách kiểm tra, kết luận đọc từ số liệu ở §8.

## 5. Dữ liệu

| Dữ liệu | Nguồn | Vai trò |
|---|---|---|
| NYC TLC Yellow Trip Record Data, tháng 2025-01 (3.475.226 chuyến gốc; 3.475.204 sau lọc tháng) | https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page — Parquet: https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet | Dữ liệu chính. Đã đọc data dictionary: passenger_count 1–6, fare_amount ≥ 0, pickup ≤ dropoff. |
| UCI Bank Marketing (dataset 222) | https://archive.ics.uci.edu/dataset/222/bank+marketing | Dữ liệu thứ hai, kiểm tra tổng quát. **Không dùng biến duration** để dự báo (leakage — duration chỉ biết sau cuộc gọi). |

Mỗi thí nghiệm xuất `manifest.csv` (`data/processed/manifest.csv`) với:
dataset_name, source_url, version/download_date, schema, original_n,
filtered_n, split, sha256, license, notes. Kho chỉ chứa script tải, không
phân phối lại bản sao dữ liệu.

**Lưu ý về dữ liệu gốc:** dữ liệu TLC thật đã có lỗi tự nhiên (vd ~4,1%
fare_amount âm trong mẫu 200.000 dòng, 0,8% passenger_count ngoài 1–6).
Lỗi nhân tạo do inject **không phải** lỗi gốc của dữ liệu công khai; mọi
kết luận chỉ nói về lỗi đã inject (Mục 13 hướng dẫn).

## 6. Pipeline và lineage

3 lớp **raw → clean → mart**, 7 tác vụ biến đổi, 3 báo cáo, 3 KPI:

```
raw.trips --T1 filter_valid_time--> clean.trips_time_ok
  --T2 filter_fare--> clean.trips_fare_ok --T3 dedup--> clean.trips_dedup
  --T4 impute_passenger--> clean.trips
  --T5 derive_duration / T6 derive_fare_per_mile--> mart.trips_enriched
  --T7 aggregate_daily--> mart.daily_kpi
  --> R1 daily_trips_revenue (count, sum fare)
  --> R2 weekly_fare_trend (sum fare)
  --> R3 duration_passenger (avg duration, count)
KPI: count_trips | sum_fare (fare_amount) | avg_duration (phút)
```

Lineage mức bảng và cột: `src/lineage.py`, `results/lineage.json`;
OpenLineage events (START/COMPLETE cho T1–T7): `results/lineage_events.jsonl`.
Độ bao phủ lineage trong demo: 1,00.

## 7. 10 quy tắc chất lượng (`src/rules.py`)

R01 pickup không null · R02 dropoff không null · R03 pickup ≤ dropoff ·
R04 fare ≥ 0 · R05 fare không null · R06 passenger_count 1–6 và không null ·
R07 trip_distance ≥ 0 và không null · R08 total_amount ≥ 0 ·
R09 cột bắt buộc không null (VendorID, PULocationID, DOLocationID, payment_type) ·
R10 duy nhất theo (pickup, dropoff, PULocationID, fare_amount).
Mỗi quy tắc ghi rõ expectation Great Expectations tương đương; demo cài
đặt bằng DuckDB/pandas (GX không cài trong demo vì nặng — xem §10).

## 8. Cách chạy

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt

# 1. Ingest (cần file Parquet gốc ở data/raw/ — tải bằng curl, xem 01_ingest_tlc.py)
.venv/bin/python scripts/01_ingest_tlc.py --month 2025-01
# 2. Lineage + OpenLineage events
.venv/bin/python scripts/02_build_lineage.py --schema configs/pipeline.yml
# 3. Fault injection (tỉ lệ 1/5/10%, seed 1001-1010)
.venv/bin/python scripts/03_inject_errors.py --rate 0.05 --seed 1001
.venv/bin/python scripts/03_inject_errors.py --rate 0.05 --seed 1001 --distribution time_cluster
# 4. So sánh chính sách (demo nhanh: 3 seeds; --full: 10 seeds x 3 rates x 3 phân bố)
.venv/bin/python scripts/04_compare_policies.py --budget 0.1
.venv/bin/python scripts/04_compare_policies.py --budget 0.1 --full
.venv/bin/python scripts/04_compare_policies.py --budget 0.1 --ablation no_lineage
# 5. Kiểm tra tổng quát Bank Marketing (không dùng duration)
.venv/bin/python scripts/05_bank_check.py --seed 1001
# Unit test (ví dụ tay Mục 4 + quy tắc + công thức)
.venv/bin/python -m unittest discover -s tests -v
```

## 9. Kết quả chạy thật (xem chi tiết trong `results/`)

Chạy đầy đủ `--full`: 10 seeds 1001–1010, rates 1/5/10%, 3 phân bố
(uniform / time_cluster / group_cluster), mẫu 50.000 dòng, máy Linux
4 CPU, Python 3.12.3, pandas 3.1.1, DuckDB 2.0.1 — 1.800 dòng kết quả
trong `results/comparison.csv`, tóm tắt trong `results/summary_full.md`,
hình trade-off trong `figures/tradeoff.png`.

MAPE trung bình (mean qua 10 seeds) theo rate và phân bố, B=10%:

| rate / phân bố | dirty | random | error_rate | frequency | proposed | activeclean |
|---|---|---|---|---|---|---|
| 1% uniform | 0,0100 | 0,0091 | 0,0077 | 0,0090 | 0,0094 | **0,0069** |
| 5% uniform | 0,0496 | 0,0445 | 0,0398 | 0,0445 | 0,0471 | **0,0357** |
| 5% time_cluster | 0,0496 | 0,0449 | 0,0407 | 0,0440 | 0,0473 | **0,0362** |
| 5% group_cluster | 0,0406 | 0,0362 | 0,0355 | **0,0270** | 0,0396 | 0,0318 |
| 10% uniform | 0,0991 | 0,0890 | 0,0815 | 0,0890 | 0,0947 | **0,0732** |
| 10% group_cluster | 0,0808 | 0,0726 | 0,0724 | **0,0532** | 0,0790 | 0,0650 |

**Đọc thật, không tô hồng:** proposed trong thiết lập demo này **không
thắng** ở bất kỳ ô rate/phân bố nào; nó giảm MAPE so với dirty nhưng kém
hơn baseline tốt nhất trong từng ô (activeclean, error_rate hoặc frequency
tuỳ ô). Ablation (3 seeds, rate 5%): bỏ lineage (0,0469 ở B=10%), bỏ
trọng số KPI (0,0462) và bỏ confidence (0,0462) đều gần như không đổi so
với proposed đầy đủ (0,0462) — tức các thành phần này đóng góp rất ít
trong thiết lập này. Kiểm tra Bank Marketing (1 seed): acc true 0,8980,
dirty 0,8987, random 0,8993, proposed 0,8980; F1 true 0,3319, dirty 0,3333,
random 0,3406, proposed 0,3319 — chênh lệch trong nhiễu, không kết luận được.

Nguyên nhân đã kiểm chứng: (1) dữ liệu gốc đã có ~4,1% fare âm nên quy
tắc fare vi phạm chủ yếu do lỗi tự nhiên — oracle repair chỉ sửa lỗi đã
inject nên ngân sách bị lãng phí vào bản ghi lỗi tự nhiên (precision
của proposed chỉ 0,02–0,24 ở B = 10% tuỳ ô; 0,03–0,43 tính trung bình mọi ngân sách); có tới 11.158 dòng vi phạm ≥1 quy tắc,
vượt ngân sách B=20% (10.125 dòng), nên không chính sách nào dựa trên
quy tắc có thể bao phủ hết lỗi inject; (2) lỗi outlier fare×10 **không
vi phạm** quy tắc fare ≥ 0 — 500/625 dòng outlier không bị quy tắc nào
phát hiện — cần thêm quy tắc chặn trên cho fare (hướng phát triển);
(3) ActiveClean-inspired thắng vì nó chọn theo |fare| trong số bản ghi
vi phạm nên bắt được outlier lớn; frequency thắng ở group_cluster vì
lỗi tập trung đúng ở các zone đông chuyến nhất.
Kết luận này là **bằng chứng phản biện** cho RQ1/RQ3 trong thiết lập demo,
không phải thất bại của code: xem `results/summary_full.md` và dữ liệu
thô `results/comparison.csv` (1.800 dòng).

## 10. Công cụ và giới hạn

- **Dùng:** DuckDB + PyArrow (đọc Parquet), pandas/numpy, scikit-learn
  (chỉ cho kiểm tra Bank Marketing), matplotlib (hình trade-off),
  OpenLineage events dạng JSONL (không cần server).
- **Great Expectations:** quy tắc được cài tương đương expectation
  (mapping trong `src/rules.py`); GX thật không cài trong demo vì nặng,
  có thể thay thế trực tiếp vì cùng ngữ nghĩa kiểm tra.
- **Delta Lake:** chỉ phần mở rộng theo hướng dẫn (cần Spark), không có
  trong demo; không đồng nhất Delta Lake với Data Mesh (Mục 13).
- **Deequ / tadv / DQuag:** chỉ là tài liệu tham khảo liên quan, không
  phải baseline chính của đề tài này (baseline bắt buộc: Random,
  Highest-error-rate, Frequency, Proposed, thêm ActiveClean-inspired).
- **Giới hạn:** mẫu demo 50.000 dòng (không phải toàn bộ tháng);
  repair là oracle theo ground-truth log (đo hiệu quả của việc *chọn*,
  không đo khả năng sửa thật); trọng số KPI và chi phí là giả định;
  kết quả chỉ có giá trị trong thiết lập này, không khẳng định áp dụng
  mọi đơn vị (Mục 13).

## 11. Cấu trúc thư mục

```
data/raw/            dữ liệu gốc tải về (không commit)
data/processed/      parquet đã ingest, file inject, ground truth, manifest.csv
src/                 rules, lineage, priority, inject, kpi, metrics, data
configs/pipeline.yaml
scripts/             01_ingest_tlc.py  02_build_lineage.py  03_inject_errors.py
                     04_compare_policies.py  05_bank_check.py  make_figures.py
baselines/policies.py   5 chính sách: random, error_rate, frequency, proposed, activeclean
tests/               test_hand_example.py, test_rules.py, test_priority.py
results/             comparison.csv, summary.md, lineage.json, lineage_events.jsonl
figures/             tradeoff.png
```

## 12. Tài liệu tham khảo chính (theo Mục 5 và 14 hướng dẫn)

[1] Krishnan, S. et al. (2016). ActiveClean: Interactive Data Cleaning for
Statistical Modeling. PVLDB 9, 948–959. https://www.vldb.org/pvldb/vol9/p948-krishnan.pdf
[2] Armbrust, M. et al. (2020). Delta Lake: High-Performance ACID Table
Storage over Cloud Object Stores. PVLDB 13(12), 3411–3424.
https://www.vldb.org/pvldb/vol13/p3411-armbrust.pdf
[3] Dehghani, Z. (2020). Data Mesh Principles and Logical Architecture.
https://martinfowler.com/articles/data-mesh-principles.html
[4] NYC TLC Trip Record Data. https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
[5] UCI Bank Marketing (dataset 222). https://archive.ics.uci.edu/dataset/222/bank+marketing
[6] OpenLineage. https://openlineage.io/ · DuckDB. https://duckdb.org/ ·
Great Expectations. https://github.com/great-expectations/great_expectations
