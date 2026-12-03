# Design: Modular RAG với vòng sửa lỗi có giới hạn (hướng A)

Ngày 2026-12-03. Bổ sung cho `2026-11-22-vietnamese-legal-rag-design.md`. Chỗ nào mâu thuẫn thì design này thắng, chỉ trong phạm vi được nêu ở đây.

## 1. Mục đích

Đưa hệ thống từ Advanced RAG (pipeline tuyến tính) lên Modular RAG theo Gao et al. 2024 (arXiv 2407.21059), dùng đủ các mẫu tuyến tính, điều kiện, rẽ nhánh và vòng lặp. LLM được quyết định *bên trong* một đồ thị cố định: tách câu hỏi, đánh giá nguồn đã đủ chưa, chọn hành động sửa lỗi. Đây là project portfolio, nên mọi cải tiến phải có số đo đi kèm.

Bằng chứng xuất phát (2026-12-02, test):
- `multi_hop` có citation_recall 0,625 (n=12). 7/12 câu thiếu ít nhất một Điều, và gần như lần nào cũng là cặp Luật ↔ Nghị định hướng dẫn.
- Retrieval: dense hit@1 0,719, hybrid_rerank 0,688. Chênh nhau 2/64 câu, chưa có ý nghĩa thống kê.
- Chạy answer eval hai lần cùng cấu hình thì precision lệch khoảng 0,12. Nguyên nhân tìm được: `Gateway.chat_stream` không gửi `temperature`, nên llama-server dùng mặc định 0,8.

## 2. Mục tiêu / Không làm / Thất bại dù chạy được

| Mục tiêu | Không làm | Thất bại dù chạy được |
|---|---|---|
| multi_hop citation_recall tăng ≥ 0,15, khoảng tin cậy 95% không chứa 0 | Agent ReAct gọi tool tự do (hướng B) | Câu đơn chậm thêm > 6 s TTFT p50 hoặc chất lượng giảm > 0,03 |
| Eval đủ lớn và ít nhiễu để kết luận được | HyDE | TTFT p95 > 45 s (local), hoặc request chạm ngân sách 100 s |
| Chốt cấu hình FTS bằng số đo | Đổi embedder hoặc reranker, ingest index mới | Đường offline đổi hành vi |
| Kiến trúc module rõ ràng, trace và ablation được từng module | Thanh tiến trình trực tiếp (stream từng bước khi đang chạy) | Báo cải tiến mà không có khoảng tin cậy |
| | LangGraph, LangChain hay framework agent nào khác | Output của planner hoặc grader trở thành kênh prompt injection |

## 3. Ràng buộc

- Luật cứng CLAUDE.md: LLM self-host (Qwen3-8B Q5_K_M, llama-server `-c 16384 -np 2`, thinking tắt), cấm `langchain` trong backend, mọi lời gọi gateway có timeout và đường offline, migration chỉ additive.
- Vercel cắt request ở 120 s, ngân sách `CHAT_BUDGET_S` = 100 s. TTFT thật hiện là 17 s p50.
- Qwen3-8B gọi tool một lượt tốt (BFCL v3 60,2) nhưng nhiều lượt yếu (BFCL v4 multi-turn 35,5). Vì vậy mỗi quyết định của LLM là **một lời gọi trả JSON** (`response_format: json_schema`, gateway chuyển nguyên body sang llama-server), không dùng hội thoại tool nhiều lượt.
- Nghiên cứu: 2 vòng truy hồi đạt khoảng 95% lợi ích của 5 vòng (arXiv 2606.21553). Vòng reflection không giới hạn làm độ trễ tăng gấp 6 (arXiv 2606.05658).
- Golden set chỉ báo số liệu trên split test, mọi chỉnh sửa làm trên dev.

## 4. Các hướng đã cân nhắc

| Hướng | Đánh đổi | Kết quả |
|---|---|---|
| **A. Modular + vòng sửa lỗi giới hạn** | Thêm 1 lời gọi LLM cho mọi câu, thêm 1–2 lời gọi cho câu phức tạp. Luồng điều khiển tất định nên dễ đo, dễ fallback | **Người dùng chọn** |
| B. Agent ReAct tự do | Agentic nhất, nhưng model 8B yếu ở nhiều lượt, llama.cpp còn lỗi parse tool, dễ vượt 100 s, slot 8k token đầy nhanh | Loại. Các module của A về sau có thể dùng làm tool |
| C. Chỉ thêm graph hop do LLM chọn và multi-query | Rẻ nhất nhưng vẫn là Advanced RAG | Gộp vào A thành một hành động sửa lỗi |

## 5. Thiết kế

### 5.1 Nền đo lường (Phase 0, làm trước mọi thay đổi pipeline)

1. **`temperature: 0` cho câu trả lời** (`chat_stream`). Với tư vấn luật, câu trả lời tất định hợp lý hơn, và nó cũng là điều kiện để eval có ý nghĩa. *Quyết định của người viết.*
2. **Golden v2** `eval/golden/v2.jsonl` (v1 giữ nguyên): khoảng 60 câu mới, gồm 40 multi_hop và 20 compare, chia dev 20 / test 40. Claude soạn offline từ cặp Điều có cạnh `legal_refs` (đặc biệt cạnh `details`), rồi một lượt Claude khác kiểm chéo độc lập, theo đúng quy trình v1. Schema giữ nguyên.
3. **Answer eval ghi thêm `context_ids`** (các Điều đã đưa vào LLM) cho từng câu. Từ đó có thêm hai chỉ số: `context_recall` (gold có nằm trong context không) và `generation_recall` (gold có trong context thì LLM có trích không). Cặp chỉ số này tách lỗi truy hồi khỏi lỗi sinh.
4. **Khoảng tin cậy bootstrap ghép cặp** (1.000 mẫu) khi so hai file kết quả: `answer_eval --compare a.json b.json`.
5. **Spike JSON:** kiểm tra llama-server với Qwen3-8B có tôn trọng `response_format: {type: json_schema}` không (5 lời gọi mẫu). Nếu không, dùng `grammar` (GBNF). Ghi kết quả vào `docs/spikes.md`.

### 5.2 Retrieval: chốt nhánh FTS

- Thêm mode `dense_rerank` vào `retrieval_eval`, đo cùng `hybrid_rerank` với `full_text_weight` ∈ {1; 0,1; 0} trên dev.
- Quy tắc chọn: hit@1 cao nhất trên dev, và recall@5 không thấp hơn cấu hình hiện tại quá 0,01. Sau đó chạy test một lần.
- Cài đặt: `_hybrid` truyền `full_text_weight` qua tham số **đã có** của `hybrid_search`, không cần migration. Đường offline (không có vector) vẫn dùng FTS như cũ. Đường ghim ID giữ nguyên.

### 5.3 Pipeline mới (chỉ áp dụng khi online)

```
question ─► guard ─► PLANNER (1 lời gọi LLM, JSON)
                       │ standalone, legal_query, sub_questions[1..3]
                       ▼
            RETRIEVE song song: mỗi sub_question × mỗi mốc ngày (regex như hiện tại)
                       ▼
            MERGE có giữ chỗ: mỗi sub_question ≥ 1 Điều cha trong top 6, ID ghim đứng đầu
                       ▼
       ≥ 2 sub_questions? ── không ─► EXPAND (1-hop như cũ) ─► ANSWER v3
                       │ có
                       ▼
            GRADER (1 lời gọi LLM, JSON): sub_question nào chưa có nguồn?
                       │ đủ / round = 1 ─► EXPAND ─► ANSWER v3
                       ▼ thiếu
            CORRECT (tối đa 1 vòng): ưu tiên hàng xóm legal_refs của các Điều đã có,
            rerank theo sub_question bị thiếu; nếu không có thì tìm lại bằng `query` grader đưa
                       ▼
            EXPAND ─► ANSWER v3
```

**Planner** (`backend/app/llm/planner.py`, prompt `prompts/planner_v1.md`): thay cho condense. Chạy ở mọi lượt khi online, dùng lịch sử nếu có. Schema:
`{"standalone": str ≤ 300, "legal_query": str ≤ 300, "sub_questions": [str ≤ 200] (1..3)}`.
- `legal_query`: câu hỏi viết lại bằng thuật ngữ luật ("đuổi việc" → "đơn phương chấm dứt hợp đồng lao động"). Nó thay vai trò của HyDE mà không bịa số Điều.
- Với câu đơn: truy hồi bằng `standalone` và `legal_query`, gộp RRF (k=50 như trong SQL). Đây là multi-query, chỉ giữ nếu eval cho thấy có lợi.
- Với ≥ 2 sub_questions: mỗi sub_question là một truy vấn, không dùng `legal_query` (tránh nhân số lời gọi). *Quyết định của người viết.*
- Timeout 10 s. Lỗi, timeout hoặc JSON sai thì quay về hành vi cũ (condense từ lượt 2, nếu không thì dùng câu gốc).
- Mốc ngày vẫn lấy bằng `extract_as_ofs` (tất định, đã có test). Planner không xuất ngày. Lý do: ngày sai sẽ âm thầm chọn nhầm văn bản hiệu lực (ND293 ↔ ND399), đường offline vẫn cần regex, và tập `temporal` chỉ có n=4 nên không đo được nếu đổi sang LLM. *Người dùng chọn, 2026-12-03.*

### 5.3b Mốc ngày tương đối (regex)

Thêm vào `backend/app/legal/dates.py` các mốc tương đối, tính từ `today` (lấy từ `today_vn()`). Văn bản đầu vào đã bỏ dấu và chữ thường như các mẫu hiện có:
- "năm sau", "năm tới", "sang năm" → 01/01 của năm + 1.
- "năm nay" → `today`.
- "năm ngoái", "năm trước" → 31/12 của năm − 1.
- "tháng sau", "tháng tới" → ngày 01 của tháng kế tiếp.
- "tháng trước" → ngày cuối của tháng trước.
- "đầu năm sau/tới" → 01/01 của năm + 1.

Thứ tự ưu tiên: mốc tuyệt đối thắng mốc tương đối, sau đó mức chính xác cao hơn thắng như hiện nay. Mỗi mẫu có unit test, gồm cả ca biên tháng 12 → tháng 1 và câu không dấu. Áp dụng cho cả đường online lẫn offline. Golden không thêm câu mốc tương đối, vì đáp án đổi theo ngày chạy. Kiểm bằng unit test với `today` cố định.

**Merge có giữ chỗ** (`backend/app/retrieval/multi.py`): mỗi sub_question có danh sách ứng viên đã rerank theo chính nó. Vòng 1 lấy top-1 của từng danh sách, vòng 2 xen kẽ phần còn lại (dùng lại logic `_interleave`), bỏ trùng Điều cha, tối đa `TOP_PARENTS`. Nhiều mốc ngày thì nhân thêm danh sách. Số lời gọi `retrieve` bị chặn ở 6.

**Grader** (`backend/app/llm/grader.py`, prompt `prompts/grader_v1.md`): chỉ chạy khi có ≥ 2 sub_questions. Input gồm sub_questions và danh sách `[S#] tiêu đề + 300 ký tự đầu` của từng nguồn. Schema:
`{"covered": {"<i>": ["S#", …]}, "missing": [int], "query": str ≤ 200 | null}`.
- `missing` rỗng thì đi tiếp.
- `missing` không rỗng thì chạy **Correct** một lần:
  1. Lấy hàng xóm của các Điều đang có qua `legal_refs` (cả chiều xuôi lẫn chiều `details` ngược, cùng truy vấn với `expand`), lọc theo hiệu lực ngày, rồi rerank theo sub_question bị thiếu. Lấy tối đa 2.
  2. Nếu không có hàng xóm nào có điểm rerank > 0, gọi `retrieve(query hoặc sub_question)`.
- Timeout 10 s. Lỗi thì bỏ qua grader.

**Answer v3** (`prompts/answer_v3.md`, `PROMPT_VERSION = "answer_v3"`): thêm khối "Các ý cần trả lời" liệt kê sub_questions (qua `_safe`), yêu cầu trả lời từng ý, mỗi ý có [S#]. Câu đơn thì không thêm khối này, nên nội dung tương đương v2.

**An toàn:** output của planner và grader chỉ được dùng làm chuỗi truy vấn và danh sách số nguyên. Chúng không bao giờ được nối vào system prompt. Sub_questions đi qua `strip_injection` và `_safe` trước khi vào answer prompt. Độ dài bị cắt theo schema.

**Ngân sách thời gian:** planner 10 s, grader 10 s, correct 1 vòng (embed 8 s, rerank 8 s), tất cả đã có timeout riêng. Thêm một trần chung cho giai đoạn trước khi sinh: `PREFLIGHT_BUDGET_S` = 45 s. Vượt trần thì dừng sửa lỗi và trả lời bằng những gì đang có.

**Minh bạch:** sau `start`, phát một data part `data-steps` dạng `[{step, detail}]` (ví dụ `plan: 2 ý`, `check: thiếu ý 2`, `follow_refs: BLLD:D63`). UI hiển thị trong khối nguồn dạng "Cách tìm" (collapsible). Phần này *không* stream trực tiếp. *Quyết định của người viết:* stream trực tiếp đòi đưa `build_plan` vào trong stream, làm đổi ngữ nghĩa lỗi HTTP.

**Trace:** thêm span `plan`, `retrieve[i]`, `grade`, `correct`. Meta ghi thêm `sub_questions`, `rounds`, `correct_action`.

**Công tắc ablation** (env, cùng kiểu `EXPAND_MAX_EXTRA`): `PLANNER_ENABLED` (mặc định 1), `CORRECT_MAX_ROUNDS` (mặc định 1, 0 thì tắt grader).

### 5.4 Đo và tiêu chí nhận

Chạy trên dev để chỉnh, test chạy một lần cho cấu hình cuối, trên test v1 + v2 gộp lại. Bốn cấu hình ablation, mỗi cấu hình được bật cộng dồn:
1. baseline (temp 0)
2. + FTS đã chốt
3. + planner/merge
4. + grader/correct

Nhận khi:
- multi_hop + compare citation_recall tăng ≥ 0,15 so với (1), khoảng tin cậy không chứa 0.
- single, numeric, refusal, injection không giảm quá 0,03.
- TTFT p95 local ≤ 45 s. Câu đơn TTFT p50 tăng ≤ 6 s.

Module nào không đạt lợi ích trên dev thì để mặc định tắt và ghi lại trong `ABLATION.md`. Điều này cũng là một kết quả hợp lệ.

## 6. Những gì để builder tự quyết

Tên hàm nội bộ, cách chia commit, nội dung cụ thể của các prompt (trong giới hạn schema), cách hiển thị `data-steps` theo design system hiện có.

## 7. Tài liệu phải cập nhật

`docs/architecture.md`, sơ đồ trong `frontend/src/components/about/ArchitectureDiagram`, `eval/results/ABLATION.md`, README (EN + VI), ADR mới `docs/adr/` (Advanced → Modular, vì sao không làm ReAct), `docs/api-contract.md` (`data-steps`).
