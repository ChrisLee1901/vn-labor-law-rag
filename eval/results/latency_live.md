# Latency chạy thật (backend local -> Supabase -> gateway Kaggle)

n=16 câu, giây.

| | p50 | p95 |
|---|---|---|
| TTFT | 10.77 | 14.68 |
| Tổng | 14.66 | 28.49 |

Lưu ý: gọi từ máy dev (không qua Vercel), nên cộng thêm độ trễ mạng tới Sydney khi deploy.

TTFT 10,8 s khác xa 0,77 s của spike LLM: spike gọi thẳng llama-server với prompt ngắn, còn đây là cả chuỗi (condense, embed, hybrid, rerank 40 ứng viên, expand, rồi prefill vài nghìn token ngữ cảnh). Câu bị từ chối (không gọi LLM) mất khoảng 5 s, tức rerank và embed qua ngrok chiếm nửa thời gian đó. Chưa tối ưu; ứng viên: giảm số ứng viên rerank, prefill nhanh hơn (cache prompt), đặt tau/giới hạn nguồn.
