# Tóm tắt đầy đủ — thí nghiệm chính (10 seeds 1001-1010, mean)

MAPE = sai số tuyệt đối tương đối trung bình của 3 KPI (count_trips, sum_fare, avg_duration) so với KPI thật (trước injection). Càng thấp càng tốt.

## error_rate=0.01, distribution=group_cluster (MAPE dirty = 0.0081)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0075 | 0.0070 | 0.0063 | 0.0053 | 0.030 |
| error_rate | 0.0080 | 0.0076 | 0.0070 | 0.0004 | 0.041 |
| frequency | 0.0075 | 0.0053 | 0.0053 | 0.0053 | 0.045 |
| proposed | 0.0081 | 0.0081 | 0.0079 | 0.0052 | 0.027 |
| random | 0.0080 | 0.0077 | 0.0073 | 0.0066 | 0.010 |

## error_rate=0.01, distribution=time_cluster (MAPE dirty = 0.0098)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0086 | 0.0078 | 0.0071 | 0.0065 | 0.049 |
| error_rate | 0.0099 | 0.0086 | 0.0079 | 0.0003 | 0.054 |
| frequency | 0.0097 | 0.0093 | 0.0087 | 0.0078 | 0.010 |
| proposed | 0.0098 | 0.0096 | 0.0093 | 0.0065 | 0.031 |
| random | 0.0097 | 0.0094 | 0.0088 | 0.0080 | 0.010 |

## error_rate=0.01, distribution=uniform (MAPE dirty = 0.0100)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0084 | 0.0077 | 0.0069 | 0.0065 | 0.053 |
| error_rate | 0.0098 | 0.0085 | 0.0077 | 0.0003 | 0.059 |
| frequency | 0.0100 | 0.0096 | 0.0090 | 0.0081 | 0.010 |
| proposed | 0.0100 | 0.0099 | 0.0094 | 0.0065 | 0.033 |
| random | 0.0099 | 0.0095 | 0.0091 | 0.0081 | 0.011 |

## error_rate=0.05, distribution=group_cluster (MAPE dirty = 0.0406)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0373 | 0.0350 | 0.0318 | 0.0239 | 0.129 |
| error_rate | 0.0401 | 0.0404 | 0.0355 | 0.0267 | 0.161 |
| frequency | 0.0376 | 0.0275 | 0.0270 | 0.0270 | 0.234 |
| proposed | 0.0403 | 0.0407 | 0.0396 | 0.0337 | 0.124 |
| random | 0.0402 | 0.0384 | 0.0362 | 0.0322 | 0.049 |

## error_rate=0.05, distribution=time_cluster (MAPE dirty = 0.0496)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0434 | 0.0398 | 0.0362 | 0.0296 | 0.197 |
| error_rate | 0.0492 | 0.0497 | 0.0407 | 0.0327 | 0.193 |
| frequency | 0.0492 | 0.0473 | 0.0440 | 0.0395 | 0.052 |
| proposed | 0.0491 | 0.0494 | 0.0473 | 0.0403 | 0.154 |
| random | 0.0491 | 0.0474 | 0.0449 | 0.0398 | 0.048 |

## error_rate=0.05, distribution=uniform (MAPE dirty = 0.0496)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0430 | 0.0388 | 0.0357 | 0.0291 | 0.205 |
| error_rate | 0.0490 | 0.0492 | 0.0398 | 0.0324 | 0.198 |
| frequency | 0.0491 | 0.0475 | 0.0445 | 0.0399 | 0.051 |
| proposed | 0.0489 | 0.0491 | 0.0471 | 0.0396 | 0.161 |
| random | 0.0490 | 0.0470 | 0.0445 | 0.0396 | 0.050 |

## error_rate=0.1, distribution=group_cluster (MAPE dirty = 0.0808)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0749 | 0.0704 | 0.0650 | 0.0529 | 0.226 |
| error_rate | 0.0807 | 0.0798 | 0.0724 | 0.0594 | 0.243 |
| frequency | 0.0757 | 0.0560 | 0.0532 | 0.0532 | 0.425 |
| proposed | 0.0782 | 0.0814 | 0.0790 | 0.0667 | 0.311 |
| random | 0.0802 | 0.0765 | 0.0726 | 0.0646 | 0.094 |

## error_rate=0.1, distribution=time_cluster (MAPE dirty = 0.0977)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0878 | 0.0791 | 0.0737 | 0.0623 | 0.322 |
| error_rate | 0.0982 | 0.0953 | 0.0818 | 0.0696 | 0.291 |
| frequency | 0.0968 | 0.0934 | 0.0868 | 0.0777 | 0.099 |
| proposed | 0.0933 | 0.0979 | 0.0940 | 0.0780 | 0.409 |
| random | 0.0967 | 0.0928 | 0.0881 | 0.0787 | 0.098 |

## error_rate=0.1, distribution=uniform (MAPE dirty = 0.0991)

| policy | B=1% | B=5% | B=10% | B=20% | precision (mean) |
|--------|------|------|-------|-------|------------------|
| activeclean | 0.0882 | 0.0788 | 0.0732 | 0.0622 | 0.337 |
| error_rate | 0.0996 | 0.0961 | 0.0815 | 0.0696 | 0.304 |
| frequency | 0.0984 | 0.0948 | 0.0890 | 0.0801 | 0.095 |
| proposed | 0.0947 | 0.0991 | 0.0947 | 0.0778 | 0.431 |
| random | 0.0981 | 0.0942 | 0.0891 | 0.0796 | 0.096 |

## Ablation (3 seeds 1001-1003, rate 0.05, uniform) — MAPE của proposed

Lưu ý: hàng `none` là chạy nhanh 3 seeds (không phải trung bình 10 seeds ở bảng trên), để so sánh công bằng với các ablation cũng chạy 3 seeds.

| ablation | B=1% | B=5% | B=10% | B=20% |
|----------|------|------|-------|-------|
| none (3 seeds, chạy nhanh) | 0.0483 | 0.0484 | 0.0462 | 0.0390 |
| no_lineage | 0.0490 | 0.0491 | 0.0469 | 0.0390 |
| no_kpi_weight | 0.0479 | 0.0484 | 0.0462 | 0.0351 |
| no_confidence | 0.0483 | 0.0484 | 0.0462 | 0.0390 |

## Bank Marketing (1 seed 1001, B=10%, không dùng duration)

- acc: true=0.8980, dirty=0.8987, random=0.8993, proposed=0.8980
- F1: true=0.3319, dirty=0.3333, random=0.3406, proposed=0.3319
- Chênh lệch trong nhiễu (1 seed): kiểm tra tổng quát này không kết luận được.