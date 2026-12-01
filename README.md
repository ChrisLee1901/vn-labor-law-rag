# Trợ lý Pháp luật Lao động

Trợ lý Pháp luật Lao động là hệ thống RAG pháp luật lao động tiếng Việt end-to-end: thu thập và cấu trúc văn bản, truy hồi lai, sinh câu trả lời có trích dẫn Điều/Khoản. LLM tự host trên Kaggle; giao diện Next.js và API FastAPI chạy trên Vercel.

> Thông tin tham khảo, không phải tư vấn pháp lý.

## Demo

Video và GIF: chưa quay (chờ bản deploy production).

## Kiến trúc

```
Trình duyệt → Next.js → FastAPI (Vercel, syd1) → Supabase pgvector (hybrid RRF)
                                   └→ ngrok → Gateway Kaggle: embedder + reranker + Qwen3-8B (llama.cpp)
```

- Truy hồi: FTS + dense (`halfvec 1024`) gộp RRF, rerank, mở rộng 1 bước theo tham chiếu chéo, lọc theo hiệu lực tại ngày hỏi.
- Trả lời: prompt có nguồn `[S1..Sn]`, kiểm tra trích dẫn hợp lệ, từ chối khi điểm rerank dưới ngưỡng.
- Kaggle tắt thì app vẫn chạy: chỉ FTS, danh sách Điều, hoặc câu trả lời đã lưu.

Chi tiết: [`docs/architecture.md`](docs/architecture.md). Các quyết định: [`docs/adr/`](docs/adr/).

## Kết quả đánh giá

Chưa có số liệu thật (eval cần Kaggle bật). Đã đo: TTFT p50 0,77 s, 36,5 token/s trên T4 x2, SSE qua ngrok 150/150 sự kiện ([`docs/spikes.md`](docs/spikes.md)). Bảng ablation, latency, refusal sẽ vào đây sau khi chạy eval trên split test (80 câu).

## Chạy thử

Production: chưa deploy. LLM chỉ bật khi demo; chế độ ngoại tuyến vẫn hoạt động.

## Chạy local

```bash
cd backend && uv sync && uv run pytest -q          # cần Docker cho test DB: bash scripts/test-db.sh
cd frontend && pnpm install && pnpm test && pnpm dev   # :3000, dùng mock SSE khi chưa có backend
uv run --with-requirements kaggle/requirements-test.txt pytest kaggle/tests -v
```

Chạy thật cần Supabase, ngrok và notebook Kaggle: xem [`docs/runbook-kaggle.md`](docs/runbook-kaggle.md), [`docs/deploy.md`](docs/deploy.md). Biến môi trường: [`CLAUDE.md`](CLAUDE.md).

## CI/CD

GitHub Actions: lint, test, kiểm migration, cổng eval (tụt > 3 điểm thì đỏ), rồi `vercel deploy --prebuilt`. Check bắt buộc là `ci-ok`. Xem [`docs/ci.md`](docs/ci.md).

## Giới hạn & rủi ro

- Kaggle cấm "server farming": notebook chỉ bật khi demo, tài khoản có thể bị khóa.
- Dự luật sửa BLLĐ (đề xuất hiệu lực 01/03/2027) và dự thảo sửa Luật BHXH: khi có văn bản mới phải ingest index mới.
- Golden set do Claude soạn và kiểm chéo, người chỉ đọc thử 20 câu.
- Phụ lục NĐ 399 chưa được xử lý đầy đủ.

## Nguồn dữ liệu

Văn bản quy phạm pháp luật lấy từ congbao.chinhphu.vn, không được bảo hộ quyền tác giả (Điều 15 Luật Sở hữu trí tuệ).
