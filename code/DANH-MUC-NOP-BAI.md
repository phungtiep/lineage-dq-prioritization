# Danh muc nop bai — CSE631 De tai 04
Ho ten: TIEP SY MINH PHUNG — MSHV: 2582003077
GVHD: TS. Nguyen Khac Chien — Hoc phan CSE631
De tai: Uu tien kiem soat va lam sach du lieu trong Lakehouse theo nguon goc
va tac dong den chat luong phan tich

## 1. Bao cao Do an mon hoc (file Word)
Bao-cao-CSE631-De-tai-04.docx — 20 trang, tieng Viet.
Noi dung: phat bieu bai toan, RQ1-RQ3, cong thuc impact/priority,
vi du tinh tay, cong trinh lien quan (ActiveClean, Delta Lake, Data Mesh),
thiet ke thuc nghiem, Bang 3 baseline vs proposed, Bang 4 ablation,
ket luan trung thuc (proposed khong thang o nao).

## 2. Slide bao cao (15-20 slide)
Slide-CSE631-De-tai-04.pptx — 16 slide, tieng Viet, co ghi chu thuyet trinh.
Trinh bay khoang 10-15 phut, sau do hoi-dap (xem lich trinh o cuoi file nay).

## 3. Code thuc nghiem
Thu muc code-demo/ — chay duoc tren Ubuntu 22.04, Python 3.12.
Gom: README.md, HUONG-DAN-CHAY-DEMO-UBUNTU-22.04.md, requirements.txt,
configs/pipeline.yaml, scripts/01-05, src/, baselines/, tests/ (13/13 pass),
results/comparison.csv (1.800 dong), results/summary*.md,
figures/tradeoff.png, data/raw/ (NYC TLC 2025-01 Parquet 57MB +
UCI Bank Marketing zip), data/processed/manifest.csv,
ground_truth va du lieu inject mau.
Khong gom .venv va data/processed/tlc_2025_01.parquet (ban sao trung lap
cua file raw, 68MB) — chay script 01 se tai tao lai file nay.

## Lich trinh thuyet trinh 10-15 phut (goi y)
0-2 phut: bai toan va dong luc
2-4 phut: cong trinh lien quan va khoang trong
4-7 phut: mo hinh, cong thuc, thuat toan, vi du tinh tay
7-11 phut: thiet ke thuc nghiem, du lieu, baseline, ket qua that
11-13 phut: vi sao proposed khong thang, han che, huong phat trien
13-15 phut: ket luan va hoi-dap
