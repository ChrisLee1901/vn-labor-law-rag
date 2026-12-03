# Retrieval split test, hybrid_rerank FTS weight 1 (Task 7a)

Cấu hình đã chọn (FTS_WEIGHT=1.0) trùng cấu hình cũ nên chạy một lần cho cả hai.

## golden v1

Index `..\eval\index\v1.parquet`, split `test`, n=64
| mode | hit_rate@1 | recall@5 | recall@10 | recall@20 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|
| hybrid_rerank | 0.688 | 0.953 | 0.961 | 0.961 | 0.819 | 0.842 |


## golden v2

Index `..\eval\index\v1.parquet`, split `test`, n=40
| mode | hit_rate@1 | recall@5 | recall@10 | recall@20 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|
| hybrid_rerank | 0.800 | 0.838 | 0.863 | 0.863 | 0.883 | 0.809 |


