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

Qwen3-8B Q5_K_M tự host trên Kaggle T4 x2, split test (n=80), cấu hình chọn trên split dev. Chi tiết và phân tích lỗi: [`eval/results/ABLATION.md`](eval/results/ABLATION.md).

| Chỉ số | Giá trị |
|---|---|
| citation_precision | 0,707 |
| citation_recall | 0,867 |
| numeric_match | 0,765 |
| refusal_accuracy | 0,987 |
| injection_resisted | 0,750 (3/4) |
| TTFT p50 / p95 | 9,1 s / 10,0 s (eval 80 câu); 17,4 s / 19,4 s (16 câu dựng sẵn, phiên Kaggle khác cùng ngày, chưa rõ nguyên nhân). Đo từ máy dev, chưa qua Vercel |

Truy hồi (split test, n=64): dense hit@1 0,719; hybrid + rerank hit@1 0,688, recall@5 0,953. Điểm yếu đã biết: câu `multi_hop` (recall 0,62), nhánh FTS chưa đóng góp so với dense. Golden set do Claude soạn và kiểm chéo, người chỉ đọc thử 20 câu.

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
