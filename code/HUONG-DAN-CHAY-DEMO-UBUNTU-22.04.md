# Hướng dẫn chạy demo CSE631 Đề tài 04 trên Ubuntu 22.04

Học phần CSE631, Cao học Công nghệ thông tin — GVHD: TS. Nguyễn Khắc Chiến
Đề tài 04: Ưu tiên kiểm soát và làm sạch dữ liệu trong Lakehouse theo nguồn gốc
và tác động đến chất lượng phân tích
(Lineage- and Impact-Aware Data Quality Prioritization in Lakehouse Pipelines)

File này chỉ hướng dẫn chạy lại code demo trong thư mục này
(`demo-code-padqil/`). Báo cáo Word và slide đi kèm đã đồng bộ với code này:
cùng tên đề tài, cùng RQ1–RQ3, cùng công thức, cùng 5 chính sách, cùng số liệu
trong `results/comparison.csv`.

## 1. Máy cần có gì

- Ubuntu 22.04 (64-bit), ít nhất 4 GB RAM trống, ít nhất 5 GB ổ trống.
  Dữ liệu NYC TLC tháng 01/2025 khoảng 57 MB, cộng môi trường ảo và kết quả
  chạy lại khoảng vài trăm MB.
- Có mạng để tải dữ liệu NYC TLC và cài gói Python.
- Python 3.12 là bản đã kiểm chứng chạy được demo này
  (máy chạy demo gốc: Linux 4 CPU, Python 3.12.3, pandas 3.1.1, DuckDB 2.0.1).
  Ubuntu 22.04 mặc định chỉ có Python 3.10, nên cần cài Python 3.12 theo
  mục 2 dưới đây. Không dùng Python 3.10 để chạy demo này nếu chưa kiểm tra,
  vì chưa được kiểm chứng.

## 2. Cài đặt hệ thống (chạy một lần)

Mở Terminal trên Ubuntu 22.04, chạy lần lượt:

```bash
sudo apt update
sudo apt install -y software-properties-common curl git unzip
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3.12-dev
python3.12 --version
```

Kết quả mong đợi: `Python 3.12.x`.

Kiểm tra ổ trống trước khi chạy:

```bash
df -h ~
free -h
```

## 3. Lấy code demo

Nếu bạn đã có sẵn thư mục `demo-code-padqil/` thì dùng luôn thư mục đó,
không cần tải lại. Nếu chưa có, copy toàn bộ thư mục này sang máy Ubuntu 22.04,
giữ nguyên cấu trúc bên trong:

```text
demo-code-padqil/
├── README.md
├── HUONG-DAN-CHAY-DEMO-UBUNTU-22.04.md   (file này)
├── requirements.txt
├── configs/pipeline.yaml
├── scripts/01_ingest_tlc.py
├── scripts/02_build_lineage.py
├── scripts/03_inject_errors.py
├── scripts/04_compare_policies.py
├── scripts/05_bank_check.py
├── scripts/make_figures.py
├── src/
├── baselines/
├── tests/
├── data/raw/          (chưa có dữ liệu gốc — tải ở mục 4)
├── data/processed/
├── results/
└── figures/
```

Lưu ý: thư mục `data/raw/` không chứa bản sao dữ liệu NYC TLC trong kho mã
nguồn, theo đúng yêu cầu về license trong hướng dẫn giảng viên. Chỉ có
script tải dữ liệu, không phân phối lại bản sao.

Vào thư mục code:

```bash
cd demo-code-padqil
pwd
```

## 4. Tạo môi trường ảo và cài gói

```bash
python3.12 -m venv .venv
.venv/bin/python --version
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

File `requirements.txt` gồm: duckdb, pyarrow, pandas, numpy, scikit-learn,
matplotlib, pyyaml. Không cần Spark hay Delta Lake để chạy demo này
(Delta Lake chỉ là phần mở rộng theo hướng dẫn, không dùng trong demo).

Nếu `pip install` báo lỗi mạng, chạy lại lệnh đó một lần nữa. Nếu vẫn lỗi,
kiểm tra mạng rồi mới chạy tiếp, đừng bỏ qua bước này.

## 5. Tải dữ liệu NYC TLC tháng 01/2025

Tạo thư mục và tải file Parquet gốc (57 MB):

```bash
mkdir -p data/raw
curl -L -o data/raw/yellow_tripdata_2025-01.parquet \
  https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet
ls -lh data/raw/
```

Kiểm tra nhanh file tải về có đúng không (so với manifest đã có sẵn):

- Số chuyến gốc: 3.475.226
- Sau lọc tháng: 3.475.204
- SHA256: `9af277e4…488a` (xem đầy đủ trong `data/processed/manifest.csv`
  và `README.md` mục 5)

Nếu file tải về nhỏ hơn nhiều so với 57 MB, tức là tải chưa xong — xóa file
đó đi và tải lại.

Dữ liệu thứ hai UCI Bank Marketing được script `05_bank_check.py` tải/xử lý
theo cách của code demo; không dùng biến `duration` để dự báo.

## 6. Chạy demo theo đúng thứ tự

Chạy lần lượt 01 → 05. Đừng bỏ bước, vì bước sau dùng kết quả bước trước.

```bash
# 1. Ingest — đọc Parquet gốc, lọc tháng, ghi manifest.csv
.venv/bin/python scripts/01_ingest_tlc.py --month 2025-01

# 2. Lineage + OpenLineage events — pipeline raw-clean-mart,
#    7 tác vụ biến đổi, 3 báo cáo, 3 KPI
.venv/bin/python scripts/02_build_lineage.py --schema configs/pipeline.yaml

# 3. Fault injection — ví dụ lỗi 5%, seed 1001, phân bố đều
.venv/bin/python scripts/03_inject_errors.py --rate 0.05 --seed 1001

#    Thêm phân bố lỗi tập trung theo thời gian (tuần 8-14):
.venv/bin/python scripts/03_inject_errors.py --rate 0.05 --seed 1001 --distribution time_cluster

# 4. So sánh chính sách — chạy nhanh trước (3 seeds)
.venv/bin/python scripts/04_compare_policies.py --budget 0.1

#    Chạy đầy đủ sau (10 seeds 1001-1010, lỗi 1/5/10%, 3 phân bố)
#    Lệnh này chạy lâu hơn hẳn, chỉ chạy khi đã chạy nhanh thành công.
.venv/bin/python scripts/04_compare_policies.py --budget 0.1 --full

#    Ablation — bỏ lineage (còn no_kpi_weight, no_confidence tương tự)
.venv/bin/python scripts/04_compare_policies.py --budget 0.1 --ablation no_lineage

# 5. Kiểm tra tổng quát Bank Marketing (không dùng duration)
.venv/bin/python scripts/05_bank_check.py --seed 1001
```

Vẽ lại hình trade-off (nếu cần):

```bash
.venv/bin/python scripts/make_figures.py
```

## 7. Chạy unit test (ví dụ tính tay bắt buộc)

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Kết quả mong đợi: **13/13 test pass**, trong đó có test ví dụ tính tay
Mục 4 của hướng dẫn giảng viên: nguồn A lỗi 5%, ảnh hưởng X trọng số 3,
Y trọng số 2 → 0,05 × (3 + 2) = **0,25**; nguồn B lỗi 9%, ảnh hưởng Z
trọng số 1 → 0,09 × 1 = **0,09**, nên ưu tiên A dù tỉ lệ lỗi thấp hơn.
Ghi rõ: đây chỉ là heuristic, cần kiểm tra tương quan lỗi–sai số dashboard.

## 8. Kiểm tra kết quả chạy ra

Sau khi chạy xong, kiểm tra các file sau:

```bash
ls -lh results/ figures/
head -n 5 results/comparison.csv
cat results/summary.md
```

Các file kết quả chính:

- `results/comparison.csv` — 1.800 dòng khi chạy đầy đủ `--full`
  (10 seeds × 3 mức lỗi × 3 phân bố × 4 ngân sách × 5 chính sách)
- `results/summary.md`, `results/summary_full.md` — tóm tắt kết quả
- `results/lineage.json`, `results/lineage_events.jsonl` — lineage mức
  bảng/cột và 14 sự kiện OpenLineage
- `figures/tradeoff.png` — hình trade-off MAPE theo ngân sách
- `data/processed/manifest.csv` — manifest thí nghiệm (tên dữ liệu, nguồn,
  phiên bản/ngày tải, schema, số mẫu gốc/lọc, split, sha256, license)

Số liệu đã chạy sẵn trong bộ này (để đối chiếu, không phải số bịa):

- Ô lỗi 5%, phân bố đều, ngân sách B = 10%:
  dirty MAPE 0,0496; proposed 0,0471; error-rate 0,0398;
  ActiveClean-inspired 0,0357 (tốt nhất ô này).
- Proposed không thắng ở bất kỳ ô tỷ lệ lỗi × phân bố nào trong demo này.
  Đây là kết quả thật, đã ghi trung thực giống nhau trong báo cáo Word,
  slide và README — không tô hồng.
- Nguyên nhân đã kiểm chứng: dữ liệu gốc có ~4,1% fare âm; 11.158 dòng
  vi phạm ≥ 1 quy tắc, vượt ngân sách B = 20%; 500/625 lỗi outlier
  fare × 10 không vi phạm quy tắc fare ≥ 0.

Nếu số bạn chạy lại lệch nhẹ so với số trên, kiểm tra trước: bạn có chạy
đúng `--full`, đúng mẫu 50.000 dòng/seed và đúng seeds 1001–1010 không.
Số trong báo cáo và slide được tính từ đúng thiết lập đó.

## 9. Lỗi thường gặp trên Ubuntu 22.04

| Hiện tượng | Cách xử lý |
|---|---|
| `python3.12: command not found` | Làm lại mục 2, kiểm tra `ppa:deadsnakes/ppa` đã thêm chưa, rồi `sudo apt install -y python3.12 python3.12-venv`. |
| `pip install` lỗi SSL/mạng | Kiểm tra mạng, chạy lại lệnh pip một lần nữa, đừng chạy tiếp khi chưa cài đủ gói. |
| File Parquet tải về nhỏ bất thường | Xóa file trong `data/raw/`, tải lại bằng lệnh `curl` ở mục 5. |
| `ModuleNotFoundError: duckdb` / `pandas` | Bạn đang chạy bằng `python` hệ thống thay vì `.venv/bin/python`. Chạy lại đúng lệnh có `.venv/bin/` ở đầu. |
| Hết ổ / hết RAM giữa chừng | Dọn ổ trước khi chạy, xem `df -h` và `free -h` ở mục 2. Demo dùng mẫu 50.000 dòng, không chạy toàn bộ 3,4 triệu dòng trong vòng so sánh chính sách. |
| Chạy `--full` rất lâu | Đó là bình thường vì 10 seeds × nhiều mức lỗi/phân bố/ngân sách. Chạy bản nhanh `--budget 0.1` (không có `--full`) trước để kiểm tra code chạy được, rồi mới chạy `--full`. |
| Kết quả khác số trong báo cáo | Kiểm tra lại seeds, mức lỗi, phân bố và ngân sách B. Chỉ so sánh khi cùng thiết lập. |

## 10. Dọn dẹp và nộp bài

- Không commit dữ liệu gốc trong `data/raw/` lên Git (đã có `.gitignore`).
  Chỉ nộp script tải dữ liệu và `manifest.csv`.
- Khi nộp, kèm theo 3 món đã đồng bộ: báo cáo Word, slide PPTX và thư mục
  code demo này (kèm file hướng dẫn này).
- Nếu giảng viên hỏi vì sao proposed không thắng baseline, trả lời theo
  kết quả thật ở mục 8 và trong báo cáo/slide: lỗi tự nhiên trong dữ liệu
  gốc, quy tắc fare ≥ 0 không bắt được outlier fare × 10, và ngân sách
  không đủ bao phủ hết dòng vi phạm — kèm hướng sửa tiếp là thêm quy tắc
  chặn trên cho fare.
