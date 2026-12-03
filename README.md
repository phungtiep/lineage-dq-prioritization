# CSE631 De tai 04 — Uu tien kiem soat va lam sach du lieu trong Lakehouse theo nguon goc va tac dong den chat luong phan tich
Ho ten: TIEP SY MINH PHUNG — MSSV: 2582003077 — GVHD: TS. Nguyen Khac Chien

## Cau truc
- report/ — bao cao Word (Times New Roman, chu den, than 13pt, tieu de 14pt, gian dong 1,5; 40 trang)
- slides/ — slide bao cao PPTX 16 slide
- docs/ — file thuyet minh slide (giai thich tung slide bang loi thuong)
- code/ — code demo chay that tren Ubuntu 22.04, Python 3.12 (xem code/README.md va code/HUONG-DAN-CHAY-DEMO-UBUNTU-22.04.md)
  - code/data/raw/ — du lieu goc: chay scripts/01_ingest_tlc.py de tai NYC TLC 2025-01 Parquet + UCI Bank Marketing (file Parquet 57 MB va bao cao Word / slide PPTX la file nhi phan, up rieng, khong co trong commit text nay)
  - code/data/processed/ — manifest.csv, du lieu inject mau, ground-truth
  - code/results/ — comparison.csv (1.800 dong), summary*.md
  - code/figures/ — tradeoff.png (Hinh 2 trong bao cao)

## Chay nhanh (Ubuntu 22.04)
cd code
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/01_ingest_tlc.py
.venv/bin/python scripts/02_build_lineage.py
.venv/bin/python scripts/03_inject_errors.py
.venv/bin/python scripts/04_compare_policies.py
.venv/bin/python scripts/05_bank_check.py

## Ket qua trung thuc
Phuong phap de xuat (lineage-impact) KHONG thang baseline nao trong 36 o thi nghiem; xem report/ va code/results/summary_full.md.
