# Latency chạy thật (backend local -> Supabase -> gateway Kaggle)

n=16 câu, giây.

| | p50 | p95 |
|---|---|---|
| TTFT | 17.38 | 19.38 |
| Tổng | 21.69 | 35.22 |

Lưu ý: gọi từ máy dev (không qua Vercel), nên cộng thêm độ trễ mạng tới Sydney khi deploy.
