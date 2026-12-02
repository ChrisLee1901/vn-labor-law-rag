# ADR 0001: Tự host LLM, embedder và reranker trên Kaggle

- Trạng thái: chấp nhận

## Bối cảnh
Ràng buộc là chỉ dùng gói miễn phí và không dùng API LLM thương mại để sinh câu trả lời. Dự án là portfolio AI/ML, nên phần serving model là thứ cần kể được.

## Quyết định
Chạy Qwen3-8B Q5_K_M (llama.cpp, GPU 0), embedder và reranker tiếng Việt (GPU 1) trong một notebook Kaggle T4 x2. Một gateway FastAPI phơi `/v1/embeddings`, `/v1/rerank`, `/v1/chat/completions` sau bearer token.

## Hệ quả
- Đo thật trên T4 x2: TTFT p50 0,77 s, 36,5 token/s (`docs/spikes.md#bench`).
- Kaggle cấm "server farming": notebook chỉ bật khi demo, không keep-alive. App phải chạy được khi LLM vắng mặt (FTS-only, câu trả lời dựng sẵn).
- Cấm gọi Gemini/OpenAI/Claude trong đường trả lời. Claude chỉ dùng offline để soạn golden set (ADR 0005).
