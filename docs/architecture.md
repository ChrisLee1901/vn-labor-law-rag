# Kiến trúc hệ thống

Nguồn Mermaid của sơ đồ trên trang Giới thiệu (kể cả khối Planner, Grader/Correct và nhánh có điều kiện). Bản vẽ tay, theo giao diện sáng/tối, nằm ở `frontend/src/components/about/architecture-diagram.tsx`: sửa sơ đồ thì sửa cả hai chỗ. Thiết kế đầy đủ: `docs/superpowers/specs/2026-11-22-vietnamese-legal-rag-design.md`, cách bật Kaggle: `docs/runbook-kaggle.md`.

## Thành phần

```mermaid
flowchart LR
    B[Trình duyệt]

    subgraph V["Vercel (syd1)"]
        W["Next.js 16 (web)<br/>giao diện, /api/* chuyển sang api (Vercel Services)"]
        A["FastAPI (api)<br/>truy xuất, prompt, kiểm tra trích dẫn"]
    end

    S[("Supabase Postgres<br/>pgvector halfvec 1024 + tsvector<br/>hybrid_search RRF")]
    N["ngrok<br/>HTTPS, domain tĩnh"]

    subgraph K["Kaggle notebook (T4 x2, chỉ bật khi demo)"]
        G["Gateway FastAPI<br/>Bearer, /health /v1/*"]
        E["Embedder<br/>Vietnamese_Embedding, GPU 1"]
        R["Reranker<br/>Vietnamese_Reranker, GPU 1"]
        L["llama-server<br/>Qwen3-8B Q5_K_M, GPU 0"]
        G --> E
        G --> R
        G --> L
    end

    B --> W --> A
    A --> S
    A --> N --> G

    I["Ingest (ngoại tuyến)<br/>parse, chunk Điều/Khoản, embed"] -. "ghi index_version mới" .-> S
    I -. "embed qua cùng gateway" .-> G

    CI["GitHub Actions<br/>CI, rồi vercel deploy --prebuilt"] -. deploy .-> V
```

- Mọi route của gateway trừ `/health` đòi `Authorization: Bearer`. `LLM_BASE_URL` phải khớp mẫu ngrok, sai mẫu thì coi như ngoại tuyến.
- Kết nối DB từ Vercel qua pooler transaction mode (cổng 6543). Gọi gateway có timeout connect 3 s, read 60 s.
- Re-ingest ghi vào `index_version` mới, chuyển bằng `app_config.active_index_version`.

## Một câu hỏi, chế độ trực tuyến (Modular RAG)

Luồng theo spec `docs/superpowers/specs/2026-12-03-modular-rag-design.md` §5.3. Quyết định và kết quả đo: [ADR 0008](adr/0008-modular-rag-bounded-corrective-loop.md), [ADR 0009](adr/0009-phase3-modular-rag-outcome.md) (Phase 3), `eval/results/ABLATION.md`.

```mermaid
flowchart TD
    Q[câu hỏi] --> G[guard + chuẩn hóa NFC]
    G --> P["Planner (1 lời gọi LLM, JSON, timeout 10 s)<br/>standalone, legal_query, 1-3 sub_questions"]
    P --> R["retrieve_many: mỗi sub_question x mỗi mốc ngày (regex)<br/>hybrid_search RRF k=50, 40 ứng viên, rerank"]
    R --> M["merge giữ chỗ: mỗi sub_question >= 1 Điều cha trong top 6"]
    M --> RF{"điểm rerank cao nhất < ngưỡng?"}
    RF -- có --> REF[từ chối, không gọi LLM]
    RF -- không --> X["expand 1-hop theo legal_refs (tối đa 4 đoạn)"]
    X --> C{"cổng: >= 2 sub_questions, CORRECT_MAX_ROUNDS >= 1,<br/>docs không rỗng, còn trong PREFLIGHT_BUDGET_S (45 s)?"}
    C -- không --> A
    C -- có --> GR["Grader (1 lời gọi LLM): ý nào chưa có nguồn?"]
    GR -- đủ, hoặc lỗi --> A
    GR -- thiếu ý, còn ngân sách --> CO["correct (tối đa 1 vòng): hàng xóm legal_refs,<br/>hoặc tìm lại bằng query của grader"]
    CO --> X2["expand lại với Điều mới"]
    X2 --> A
    A["answer_v3 (trả lời từng ý, thẻ [S#])"]
    A --> V["kiểm tra [S#] hợp lệ và số Điều khớp tiêu đề nguồn"]
    V --> S["stream: source-url, data-steps, text-delta, data-status"]
```

Các bước gọi hạ tầng (embed, DB, gateway) khi đường tuyến tính, tức `PLANNER_ENABLED=0` hoặc planner lỗi (sơ đồ trình tự cũ, vẫn đúng). Khi planner bật thì có thêm lời gọi planner trước bước embed, truy hồi lặp theo từng ý, và nhánh grader/correct ở sơ đồ trên:

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant W as Next.js
    participant A as FastAPI
    participant D as Supabase
    participant G as Gateway Kaggle
    participant L as llama-server

    U->>W: câu hỏi
    W->>A: POST /api/chat
    A->>A: chuẩn hóa NFC, trích số hiệu / Điều / Khoản, dựng tsquery
    A->>G: embed câu hỏi
    G-->>A: vector 1024 chiều
    A->>D: hybrid_search (RRF k=50, 40 ứng viên, lọc hiệu lực theo ngày hỏi)
    D-->>A: đoạn ứng viên
    A->>G: rerank
    G-->>A: điểm, giữ 6 Điều cha
    A->>D: mở rộng 1 bước theo legal_refs (tối đa 4 đoạn)
    alt điểm rerank cao nhất dưới ngưỡng
        A-->>W: từ chối, không gọi LLM
    else đủ căn cứ
        A->>G: chat completions kèm nguồn [S1..Sn]
        G->>L: proxy SSE
        L-->>A: token (stream)
        A->>A: kiểm tra [S#] hợp lệ và số Điều khớp tiêu đề nguồn
        A-->>W: stream (source-url, text-delta, data-status)
    end
    W-->>U: câu trả lời kèm trích dẫn
```

Công tắc và mặc định:
- Planner: `PLANNER_ENABLED`, mặc định trong mã là `False` (Task 30d). **Production cũng đặt `0`** (planner tắt): pipeline quay về condense + một truy vấn như trước, vì bài test cuối không đạt tiêu chí nhận (recall câu một nguồn, từ chối và injection giảm, TTFT tăng). Pipeline modular là thử nghiệm tự chọn bật. Phase 3 (test v3 giữ kín, n=68, planner bật so với tắt): refusal 0,839 xuống 0,786 (`unanswerable` 0,650 xuống 0,450), injection 0,917 xuống 0,750, TTFT p50 single +7,3 s, recall +0,056 (CI chứa 0); không module nào qua quy tắc giữ, bảy công tắc tinh chỉnh đã xóa (ADR 0009).
- Grader và correct: `CORRECT_MAX_ROUNDS`, mặc định `0` (tắt) sau ablation dev. Nhánh `grade -> correct` trong sơ đồ chỉ chạy khi đặt giá trị >= 1.
- Timeout và đường lùi: planner timeout 10 s, lỗi hoặc JSON sai thì dùng câu gốc (hoặc condense từ lượt 2). Ngân sách 45 s tính từ đầu `build_plan`; quá thì bỏ grader/correct để còn thời gian stream. Gọi gateway luôn có timeout connect 3 s, read 60 s.
- Điểm rerank cao nhất dưới ngưỡng thì từ chối, không gọi LLM sinh (như trước).

Chế độ ngoại tuyến không đổi: bỏ mọi bước gọi gateway (planner, embed, rerank, grader, sinh), chỉ FTS cộng tra cứu ID bằng regex, trả danh sách Điều để đọc, hoặc câu trả lời đã lưu nếu khớp câu mẫu.
