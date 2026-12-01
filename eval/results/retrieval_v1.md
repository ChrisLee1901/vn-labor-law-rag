Index `..\eval\index\v1.parquet`, split `test`, n=64

| mode | hit_rate@1 | recall@5 | recall@10 | recall@20 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|---|
| fts | 0.078 | 0.219 | 0.312 | 0.438 | 0.153 | 0.181 |
| dense | 0.719 | 0.930 | 0.977 | 0.992 | 0.833 | 0.853 |
| hybrid | 0.312 | 0.547 | 0.836 | 0.969 | 0.451 | 0.529 |
| hybrid_rerank | 0.688 | 0.953 | 0.961 | 0.961 | 0.819 | 0.842 |

hybrid_rerank trả tối đa 6 Điều cha (đúng như API), nên recall@10/20 của dòng này xấp xỉ recall@6, không so trực tiếp với các mode khác.

Ghi chú (2026-12-02, index v1, split test, n=64, embedder AITeamVN/Vietnamese_Embedding):

- `fts` rất yếu (hit@1 0,078) và kéo `hybrid` xuống dưới `dense` (hit@1 0,312 so với 0,719). RRF cộng điểm một nhánh FTS kém nên đẩy sai thứ hạng ở top đầu, dù recall@20 của hybrid (0,969) vẫn gần dense (0,992).
- `hybrid_rerank` (cấu hình chạy thật trên API) bù lại: hit@1 0,688, recall@5 0,953, ngang `dense`. Rerank đang gánh chất lượng, nên mọi thay đổi retrieval cần đo ở mode này.
- Chưa đổi `rrf_k` hay cách dựng tsquery vì luật dự án đòi kết quả eval đi kèm; việc cải thiện nhánh FTS là ứng viên cho ablation (Task 7.2).
- n=64 chứ không phải 80 như kế hoạch: số câu test sau khi lọc của `eval/golden/v1.jsonl`.
