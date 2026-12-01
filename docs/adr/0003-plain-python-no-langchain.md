# ADR 0003: Python thuần, không LangChain/LlamaIndex

- Trạng thái: chấp nhận

## Bối cảnh
Function Python trên Vercel giới hạn 500 MB. Pipeline gồm vài bước cố định (condense, embed, search, rerank, expand, generate, kiểm trích dẫn).

## Quyết định
Viết thẳng bằng `httpx` + `psycopg`. Cấm `torch`, `transformers`, `sentence-transformers`, `langchain`, `llama-index` trong `backend/`. Phần nặng nằm ở `pipelines/` và `kaggle/`.

## Hệ quả
- Bundle nhỏ, mỗi bước là một span Langfuse rõ ràng, dễ mock bằng `respx`.
- Phải tự viết retry/timeout và đường offline; chấp nhận vì luật cứng "LLM có thể vắng mặt".
