# Retrieval theo FTS weight, split dev (Task 7a)

Index v1.parquet, DB local rag-pg. Chạy qua `retrieval_eval --split dev --fts-weight W`. dense_rerank ≡ weight 0.

## golden v1, FTS weight 1 (dense, dense_rerank, hybrid_rerank)

Index `..\eval\index\v1.parquet`, split `dev`, n=32
| mode | hit_rate@1 | recall@5 | recall@10 | recall@20 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|
| dense | 0.719 | 0.953 | 0.969 | 0.984 | 0.829 | 0.857 |
| hybrid_rerank | 0.750 | 0.922 | 0.938 | 0.938 | 0.842 | 0.846 |
| dense_rerank | 0.750 | 0.891 | 0.891 | 0.891 | 0.829 | 0.823 |


## golden v1, FTS weight 0.1 (hybrid_rerank)

Index `..\eval\index\v1.parquet`, split `dev`, n=32
| mode | hit_rate@1 | recall@5 | recall@10 | recall@20 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|
| hybrid_rerank | 0.750 | 0.891 | 0.891 | 0.891 | 0.829 | 0.823 |


## golden v2, FTS weight 1 (dense, dense_rerank, hybrid_rerank)

Index `..\eval\index\v1.parquet`, split `dev`, n=20
| mode | hit_rate@1 | recall@5 | recall@10 | recall@20 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|
| dense | 0.600 | 0.925 | 0.950 | 0.950 | 0.760 | 0.783 |
| hybrid_rerank | 0.700 | 0.825 | 0.850 | 0.850 | 0.777 | 0.751 |
| dense_rerank | 0.650 | 0.800 | 0.825 | 0.825 | 0.731 | 0.716 |


## golden v2, FTS weight 0.1 (hybrid_rerank)

Index `..\eval\index\v1.parquet`, split `dev`, n=20
| mode | hit_rate@1 | recall@5 | recall@10 | recall@20 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|
| hybrid_rerank | 0.650 | 0.800 | 0.825 | 0.825 | 0.743 | 0.726 |


## Gộp v1+v2 (theo số câu, n=52)

| cấu hình | hit@1 | recall@5 |
|---|---|---|
| dense_rerank (w=0) | 0.7115 (37/52) | 0.8558 |
| hybrid_rerank w=0.1 | 0.7115 (37/52) | 0.8558 |
| hybrid_rerank w=1 (hiện tại) | 0.7308 (38/52) | 0.8846 |

Chọn FTS_WEIGHT = 1.0 (giữ nguyên).
