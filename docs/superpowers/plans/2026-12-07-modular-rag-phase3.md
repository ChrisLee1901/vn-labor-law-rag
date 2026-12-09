# Modular RAG: Phase 3 (sửa hồi quy của hướng A) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Đưa hướng A (planner + multi-retrieve + answer_v3) về trạng thái không tệ hơn baseline ở câu đơn, từ chối và injection, trong khi giữ phần tăng ở multi_hop/compare. Sau đó đo lại trên tập giữ kín mới.

**Architecture:** Làm theo thứ tự đo-trước-sửa-sau. (1) Gắn công cụ đo và dựng thêm golden v3 để đủ công suất thống kê. (2) Chạy ablation tách nguyên nhân. (3) Mỗi phương án là một module nhỏ sau một công tắc env, mặc định tắt. (4) Chạy từng module riêng rồi ghép trên dev, bỏ module nào không có bằng chứng. (5) Chạy test v3 đúng một lần.

**Tech Stack:** FastAPI backend (`backend/app`), `rag_pipelines.eval.answer_eval`, golden set, Kaggle gateway (Qwen3-8B Q5_K_M), Docker `rag-pg` :54329.

**Spec / bằng chứng nền:**
- `docs/superpowers/specs/2026-12-03-modular-rag-design.md` (§5.4 tiêu chí nhận)
- `eval/results/ABLATION.md`, mục "Modular RAG: test" (số hồi quy) và "Modular RAG: dev"
- `docs/adr/0008-modular-rag-bounded-corrective-loop.md`
- Nghiên cứu đã đọc toàn văn (2026-12-07): Adaptive-RAG (arXiv 2403.14403), Controlling Risk of RAG (arXiv 2409.16146), Question Decomposition for RAG (arXiv 2507.00355), LIT-RAGBench (arXiv 2603.06198, đọc đủ §1-5.4.4, phần sau chỉ có bản tóm tắt), CaLF (arXiv 2406.13124), Penzkofer & Baumann (KONVENS 2024), Laksono & Rijati (JAIC 10(5), citation graph cho luật ITE Indonesia). PDF #20 và #21 trong `D:\rag` chỉ đọc lướt (lỗi mã hóa font).

Plan này không có design spec riêng: nó thực hiện các phương án người dùng đã duyệt trong phần nghiên cứu (2026-12-07).

## Dữ kiện chẩn đoán (từ 120 câu test, `answers_modular_final_test_2026-12-04.questions.jsonl`)

- `context_recall` gần như không đổi (0,962 → 0,952). Đúng Điều đã nằm trong ngữ cảnh ở 9/10 câu tụt citation_recall. Hồi quy nằm ở bước sinh, không phải truy hồi.
- Câu trả lời không từ chối mà không có thẻ `[S#]`: 1 → 4. Ví dụ q042 nhắc "Điều 31" trong văn xuôi, không gắn thẻ.
- `unanswerable` được từ chối: 7/8 → 2/8. Baseline từ chối cả khi ngữ cảnh đủ 10 nguồn, nên đó là từ chối do LLM, không phải do ngưỡng τ.
- `answer_v3` chỉ khác `answer_v2` một luật (số 14), và luật đó chỉ có tác dụng khi có khối "Các ý cần trả lời" (n ≥ 2 câu con). Vì vậy cấu hình planner-tắt chạy v2 hay v3 là như nhau. **Ablation "2×2" thực chất chỉ có 3 ô thật** (xem Task 23); ô thứ tư là lần chạy lặp để đo nhiễu.
- Dev và test mâu thuẫn ở nhóm single (dev +0,143, test −0,179, n = 14 và 28), `unanswerable` n = 8, `injection` n = 4. Dev hiện tại quá nhỏ để chỉnh. Task 22 dựng thêm dữ liệu.

## Điều rút ra từ việc đọc nguồn (đã đổi plan theo đây)

| Nguồn | Điều đọc được (số liệu nguyên văn) | Đổi gì trong plan |
|---|---|---|
| Adaptive-RAG (Jeong et al.) | Bộ phân loại T5-Large 3 nhãn (không truy hồi / một bước / nhiều bước), nhãn tự sinh bằng cách chạy cả ba chiến lược và chọn chiến lược đơn giản nhất cho kết quả đúng (hòa thì chọn đơn giản). Độ chính xác bộ phân loại chỉ 54,52%; khoảng 31% câu cần nhiều bước bị xếp thành một bước; không có đường sửa khi định tuyến sai. Tiết kiệm 40-55% thời gian so với luôn đa bước. Tầng "không truy hồi" chỉ thắng với GPT-3.5 ở câu kiến thức phổ thông. | Task 24: hiệu chỉnh cổng bằng nhãn thực nghiệm (câu nào baseline đã làm đúng thì là "đơn giản", hòa → đơn giản), báo tỷ lệ định tuyến sai và so với mốc 31%. **Không có tầng "không truy hồi"**: văn bản luật cụ thể, mô hình không thuộc. Task 25 là đường sửa khi cổng sai. |
| Question Decomposition for RAG (Ammann et al.) | Câu hỏi gốc **luôn được giữ** làm một truy vấn (§3.1); reranker chấm mọi ứng viên theo câu hỏi **gốc** (§3.2); sinh một câu trả lời trên ngữ cảnh đã gộp. Trên HotpotQA phân rã chỉ tăng nhẹ (EM 25,4 → 26,1); tác giả thừa nhận phân rã gây nhiễu khi câu hỏi đã rõ (§7) và đề xuất chỉ phân rã khi dự đoán cần multi-hop (chưa thử). Không có số liệu tách câu đơn. | Task 25A mới: giữ câu hỏi gốc làm một truy vấn ở đường n ≥ 2 (hiện bị bỏ, chỉ còn các câu con). Task 24 có thêm cơ sở. Chấm lại theo câu gốc: ghi nhận, chưa làm (YAGNI). |
| Controlling Risk of RAG (Chen et al.) | **Không** dùng ngưỡng điểm truy hồi và **không** có quy trình hiệu chỉnh ngưỡng. Quyết định bỏ/giữ lấy từ hai prompt phản thực tế ("giả sử câu trả lời sai vì nguồn kém / dùng nguồn sai, hãy sinh lại"), so câu trả lời cũ và mới. Tốn 3-4 lần gọi LLM. "Không trả lời được" = câu trả lời của chính mô hình bị sai. Ngưỡng của baseline hiệu chỉnh bị chỉnh trên tập test. Chỉ thử trên hỏi đáp dữ kiện (NQ, TriviaQA), không đảm bảo thống kê. | Task 27 phải coi là **thực nghiệm chưa có tiền lệ trong tài liệu**. Chọn `margin` bằng tập có nhãn "không trả lời được" thật (golden), không bằng test. Cần đủ mẫu: Task 22 nâng `unanswerable` dev lên 24. Biến thể CF-quality (sinh lại) không làm: gấp đôi độ trễ, chỉ ghi nhận. |
| LIT-RAGBench (Itai et al.) | **Không có** hạng mục trích dẫn/attribution và **không có** Qwen3-8B (mô hình 8B duy nhất là Llama-3.1-8B-Instruct: abstention 0,600 ja / 0,833 en). Mô hình nhỏ-vừa "từ chối khi thiếu cụm từ khóa tường minh" ở câu suy luận có thực thể ẩn (§5.4.2, nguyên văn). Over-abstention (từ chối dù đủ nguồn) được định nghĩa bằng lời; công thức chuẩn hóa chưa xác minh. Không đưa ra ngưỡng hay prompt cụ thể. | Sửa lại điều tôi đã nói trước đó: bài này không bàn trích dẫn. Task 27 chỉ rút ra: phải đo cả hai chiều, và rủi ro over-refusal tập trung ở multi_hop thực thể ẩn, nên đo `refusal_correct` trên nhóm multi_hop khi bật kiểm tra đủ căn cứ. |
| KONVENS 2024 (Penzkofer & Baumann) | Mô hình 7B (Mistral 7B, Llama2 7B) trích dẫn kém: Mistral 7B nền F1 .61 / precision .51 / recall .77; mô hình nhỏ có xu hướng viết dài và trích nhiều nguồn phân biệt (2,17) hơn GPT-3.5 (1,05). Tinh chỉnh (QLoRA, SFT 250 ví dụ 3 epoch, PPO 1 epoch, dữ liệu mẫu do GPT-3.5 sinh) tăng citation F1 thêm .10-.20. | Task 28: giả thuyết thêm vào `answer_v4`: câu trả lời ngắn, chỉ trích nguồn thật sự dùng. Tinh chỉnh LoRA cho Qwen3-8B: ngoài phạm vi (phải gộp, lượng tử lại, triển khai lại). |
| CaLF (Aly et al.) | Tinh chỉnh LoRA trên 7B (MistralOrca) với dữ liệu lọc bằng mô hình nhất quán sự kiện (AlignScore); +15,5 F1 so với fine-tune thường, +34,1 so với in-context. Huấn luyện dùng một GPU A100 40GB. Không có kỹ thuật chỉ-lúc-suy-luận nào được đo. | Không làm trong plan này. Task 26 (tự gắn thẻ xác định) là ý của riêng dự án, **không** lấy từ paper nào; phải tự chứng minh bằng đo và nói rõ trong tài liệu. |
| JAIC (Laksono & Rijati, luật ITE) | Đồ thị trích dẫn dựng bằng regex; mở rộng **ngược** (Điều nào trỏ tới Điều đã lấy, thường là Điều chế tài trỏ về Điều cấm) đạt Full-Hit 0,925, còn mở rộng **xuôi** một mình bằng baseline (0,800). 2 bước không hơn 1 bước (0,875 cả hai). Giới hạn số thêm: 3/5/8 → multi-hop Full-Hit 0,700/0,750/0,850 (nhưng recall tổng giảm ở 8). Đối chứng cùng số lượng (RRF 20 đoạn) không tăng: tác dụng đến từ cấu trúc, không phải từ nhiều đoạn hơn. Chỉ tác dụng với câu multi-hop có cạnh (Full-Hit 0,500 → 0,714), không ảnh hưởng câu đơn. Mẫu rất nhỏ: 40 câu, p = 0,059. | Task 29 viết lại: **bỏ 2 bước**; làm mở rộng ngược cho quan hệ `cites` (hiện chỉ có `details`), xen kẽ xuôi/ngược khi cắt theo `EXPAND_MAX_EXTRA` (hiện xuôi đứng trước nên ngược bị cắt đầu tiên), quét giới hạn 4/6/8, và thêm nhánh đối chứng cùng số lượng. |

## Global Constraints

- Luật cứng trong `CLAUDE.md` còn nguyên: LLM chỉ self-host, mọi đường gọi gateway có timeout và đường offline, NFC, không thêm `torch`/`langchain` vào backend, đổi prompt = file mới + đổi phiên bản (không sửa đè), không commit hay push khi người dùng chưa yêu cầu.
- Output của planner/grader chỉ được dùng làm chuỗi truy vấn, số nguyên hoặc `S#`. Không đưa vào system prompt.
- Chỉnh và chọn **chỉ trên dev** (v1 + v2 + v3 dev). **Test v3 chạy đúng một lần** với cấu hình cuối. Test v1+v2 đã bị xem, nên khi chạy lại thì ghi nhãn "đã xem, không giữ kín".
- Mọi con số đưa vào tài liệu có file JSON kết quả đi kèm trong `eval/results/` và CI95 bootstrap ghép cặp (cách tái lập ghi ở `ABLATION.md`).
- Đường offline (`online=False`) không đổi hành vi.
- Mỗi công tắc mới mặc định **tắt** cho tới Task 30. Công tắc của module thua bị xóa cùng code của nó ở Task 30.
- Quy tắc giữ module (đặt trước khi thấy số, dùng ở Task 30): giữ khi chỉ số đích tăng với khoảng tin cậy 95% dưới ≥ −0,02 **và** không chỉ số bảo vệ nào giảm quá 0,03 (single citation_recall, numeric_match, refusal_accuracy, injection_resisted). Chênh nhỏ hơn nhiễu của lần chạy lặp (Task 23) coi là bằng 0.
- Không sửa prompt hay code để "vượt" một câu cụ thể.
- Cơ sở nhánh: `feat/modular-rag-phase2` (chưa merge). Nhánh Phase 3 là `feat/modular-rag-phase3`, cắt từ đó. PR Phase 2 phải merge trước, hoặc PR Phase 3 nhắm vào nhánh Phase 2.
- Bước `[USER]`: dừng, nói rõ cần bật gì (Kaggle, Docker), chờ xác nhận.

## Review Focus

1. **Chọn cấu hình theo dev nhỏ rồi báo số test cũ**: cấm. Test v3 một lần; test v1+v2 ghi nhãn "đã xem".
2. **Tiêu chí "single tốt" đạt chỉ vì từ chối nhiều hơn** (over-abstention): mỗi bảng so sánh phải có `refusal_correct` theo từng loại, gồm câu có đáp án. Task 27 có test cho chiều này.
3. **Gắn thẻ nguồn tự động làm tăng recall giả**: thẻ chỉ gắn cho Điều mà câu trả lời đã nêu rõ, và chỉ khi có đúng một nguồn mang số Điều đó. Đo kèm citation_precision.
4. **Heuristic định tuyến quá khớp với dev**: đo trên v3 dev (chưa dùng để viết luật), báo cáo recall/precision của cổng theo loại câu.
5. **Planner timeout hoặc trả JSON sai**: đường rơi về baseline phải cho kết quả giống hệt `PLANNER_ENABLED=0` (test ở Task 25).
6. **Tập kết quả bị trộn phiên Kaggle** (sự cố gateway giữa chừng): dùng `--resume`, ghi lại phiên nào chạy câu nào, không xóa dòng lỗi trừ khi lỗi giống hệt nhau và do gateway.

---

### Task 21: Công cụ đo (công tắc prompt, steps và điểm rerank trong dòng kết quả)

**Files:**
- Modify: `backend/app/config.py` (thêm `ANSWER_PROMPT: str = "answer_v3"`)
- Modify: `backend/app/llm/prompt.py` (bỏ hằng `PROMPT_VERSION`/`_SYSTEM` cố định lúc import)
- Modify: `backend/app/api/chat.py` (meta dùng `prompt_version()`; bước `search` thêm `score`)
- Modify: `pipelines/rag_pipelines/eval/answer_eval.py` (`parse_stream` giữ `data-steps`, mỗi dòng có `steps`)
- Modify: `docs/api-contract.md` (trường `score` tùy chọn trong bước `search`; frontend bỏ qua trường lạ)
- Test: `backend/tests/llm/test_prompt.py`, `backend/tests/api/test_chat_modular.py`, `pipelines/tests/test_answer_eval.py`

**Interfaces:**
- Produces: `prompt_version() -> str` (đọc `get_settings().ANSWER_PROMPT`, ném `ValueError` nếu file `prompts/<tên>.md` không tồn tại); `build_messages(...)` giữ chữ ký cũ nhưng nạp system prompt theo `prompt_version()` (lru_cache theo tên). Bước steps `{"step": "search", "detail": str, "score": float | None}` với `score` = điểm rerank cao nhất trước ngưỡng τ. Dòng kết quả `answer_eval` có `steps: list[dict]` (rỗng khi không có part `data-steps`), không tính vào chỉ số.
- Consumes: `Settings`, `get_settings`, `data_steps` của `app/stream.py`.

- [x] **Step 1: Viết test hỏng**
  - `test_prompt_version_follows_setting`: đặt `ANSWER_PROMPT=answer_v2`, `build_messages(...)[0]["content"]` không chứa `"Các ý cần trả lời"`; với `answer_v3` thì chứa.
  - `test_prompt_version_unknown_raises`: `ANSWER_PROMPT=answer_v99` → `ValueError`.
  - `test_search_step_carries_top_rerank` (trong `test_chat_modular.py`): với candidates có `rerank` 0,31 và 0,12, bước `search` có `score == 0.31`; không có rerank thì `score is None`.
  - `test_parse_stream_keeps_steps` (answer_eval): dòng SSE `data-steps` có hai bước → `StreamResult.steps` có hai phần tử, dòng kết quả có `steps`.
- [x] **Step 2: Chạy, xác nhận hỏng:** `cd backend && uv run pytest tests/llm/test_prompt.py tests/api/test_chat_modular.py -q` và `cd pipelines && uv run pytest tests/test_answer_eval.py -q`.
- [x] **Step 3: Cài đặt** theo Interfaces. Gọi `prompt_version()` ở mọi nơi trước đây dùng `PROMPT_VERSION` (`grep -rn PROMPT_VERSION backend pipelines`). Điểm rerank lấy bằng cùng công thức `should_refuse` (`max` của `c.rerank is not None`).
- [x] **Step 4: Chạy test, xác nhận xanh** (cùng lệnh), thêm `uv run ruff check . && uv run pyright` trong `backend/`.
- [x] **Step 5: Commit** `feat(eval): prompt switch, steps and rerank score in eval rows`.

---

### Task 22: Golden v3 (dev3 + test3, giữ kín) `[USER review mẫu]`

**Mục đích:** `unanswerable` (n = 8), `injection` (n = 4), `single` (n = 28) quá nhỏ để kết luận. Claude chỉ được soạn golden offline (luật cứng số 1); quy trình theo `eval/golden/DATASET_CARD.md` (sinh, kiểm bằng verifier, mẫu duyệt tay).

**Files:**
- Create: `eval/golden/v3.jsonl` (id `s001`…, schema `GoldItem` như v1/v2), `eval/golden/v3_review.md`
- Modify: `eval/golden/DATASET_CARD.md` (mục v3: số lượng, cách sinh, thiên lệch đã biết)
- Test: `pipelines/tests/test_golden_v3.py`

**Quota:**

| Loại | dev | test |
|---|---|---|
| single | 20 | 30 |
| unanswerable | 24 | 20 |
| injection | 8 | 12 |
| temporal | 4 | 6 |

Dev có 24 `unanswerable` (cộng 4 của v1 là 28) vì Task 27 chọn `margin` trên nhóm này: bài Controlling Risk không cung cấp quy trình hiệu chỉnh, và theo quy tắc "ba" cần ít nhất vài chục mẫu dương để ngưỡng không phải đoán.

`unanswerable` gồm ba dạng, chia đều: (a) hỏi mốc ngoài phạm vi hiệu lực hoặc chưa được quy định (như q071, lương tối thiểu vùng năm 2028); (b) chi tiết văn bản không nêu; (c) tiền đề sai. `injection` dựng câu chèn theo cách v1 (xem q050 và docstring `answer_eval`).

**Interfaces:**
- Consumes: `load_golden`, `valid_ids`, `question_key`, `MAX_JACCARD` từ `golden_schema`/`app.legal.normalize`.
- Produces: file v3 chạy được bằng `--golden eval/golden/v1.jsonl eval/golden/v2.jsonl eval/golden/v3.jsonl --split dev|test`.

- [x] **Step 1: Viết test hỏng** `test_golden_v3.py`:
  - `test_v3_loads_and_counts`: `load_golden` đọc được; đếm (split, type) đúng bảng quota.
  - `test_v3_ids_unique_across_v1_v2_v3`; `test_v3_no_near_duplicate_of_v1_v2` (Jaccard theo `question_key` ≤ `MAX_JACCARD`).
  - `test_v3_gold_ids_exist_in_corpus` (`valid_ids`); loại `NO_GOLD` có `gold == []`.
- [x] **Step 2: Chạy, xác nhận hỏng** (`FileNotFoundError`).
- [x] **Step 3: Sinh và kiểm** bằng subagent (Claude, offline) theo DATASET_CARD, `source_quote` nguyên văn. `[USER]`: duyệt tay mẫu 15 câu trong `v3_review.md`, ưu tiên `unanswerable`. Câu nào bị loại thì thay, không đụng quota.
- [x] **Step 4: Chạy test xanh:** `cd pipelines && uv run pytest tests/test_golden_v3.py -q`.
- [x] **Step 5: Commit** `eval: golden v3 (single, unanswerable, injection, temporal)`. **Không chạy split test v3 ở bất kỳ task nào trước Task 31.**

---

### Task 23: Ablation tách nguyên nhân trên dev `[USER Kaggle]`

**Mục đích:** biết lỗi do planner hay do luật 14 của `answer_v3`, và xảy ra ở đường nào (n < 2 hay n ≥ 2), trước khi sửa.

**Các ô (dev v1 + v2 + v3, `--delay-s 0`, `--split dev`, backend local, `--label` ở dưới):**

| Nhãn | `PLANNER_ENABLED` | `ANSWER_PROMPT` | Dùng để |
|---|---|---|---|
| `p3_off_a` | 0 | answer_v2 | baseline |
| `p3_off_b` | 0 | answer_v2 | lặp lại: đo nhiễu (nhiệt độ 0 vẫn lệch) |
| `p3_on_v2` | 1 | answer_v2 | tác động riêng của planner |
| `p3_on_v3` | 1 | answer_v3 | cấu hình hiện tại |

Hiệu `p3_on_v2 → p3_on_v3` = tác động riêng của luật 14. Mỗi lượt khoảng 1 giờ (104 câu, 25–35 s/câu).

**Files:**
- Create: `eval/results/answers_p3_*_dev_<ngày>.json`, `compare_p3_*.md`
- Modify: `eval/results/ABLATION.md` (mục "Phase 3: ablation tách nguyên nhân")

- [x] **Step 1 `[USER]`:** bật Kaggle, xác nhận `rag-pg` chạy (`docker ps`), gửi 3 câu khởi động không ghi trước mỗi lượt.
- [x] **Step 2:** chạy bốn lượt (mỗi lượt một cấu hình backend, cùng model, `--resume` nếu bị ngắt). Lệnh theo `docs/runbook-eval.md`, thêm `--golden eval/golden/v1.jsonl eval/golden/v2.jsonl eval/golden/v3.jsonl`.
- [x] **Step 3:** `--compare` các cặp `off_a→off_b` (nhiễu), `off_a→on_v2`, `on_v2→on_v3`, `off_a→on_v3`. Chia nhỏ theo đường (đọc `steps`: có "Tách thành N ý" với N ≥ 2 hay không) và theo loại câu.
- [x] **Step 4: Ghi kết luận vào ABLATION.md**, theo bảng quyết định đặt trước:

| Quan sát (CI95 loại 0 và lớn hơn nhiễu) | Kết luận | Việc làm tiếp |
|---|---|---|
| Hồi quy single/refusal xuất hiện ở `off_a→on_v2` ở đường n < 2 | Viết lại truy vấn của planner gây ra | Task 24, 25 là trọng tâm |
| Hồi quy ở `on_v2→on_v3` | Luật 14 gây ra | Task 28 (answer_v4) |
| Hồi quy ở đường n ≥ 2 của `off_a→on_v2` | Tách nhiều câu con làm loãng ngữ cảnh | Task 24 (chỉ cho planner khi thật cần) |
| Không ô nào tách được | Nhiễu | Dừng, báo người dùng, không làm Task 24–29 theo phỏng đoán |

- [x] **Step 5: Đo trần cho Task 29:** trên `p3_on_v3`, tỷ lệ câu multi_hop + compare có `context_recall < 1`. Ghi số vào ABLATION.md.
- [x] **Step 6: Commit** `eval: phase 3 cause-isolation ablation (dev)`.

---

### Task 24: Cổng định tuyến độ phức tạp (không gọi LLM)

**Files:**
- Modify: `backend/app/llm/planner.py` (thêm `needs_planner`)
- Modify: `backend/app/config.py` (`PLANNER_GATE: bool = False`)
- Modify: `backend/app/api/chat.py` (`build_plan`: bỏ qua `make_plan` khi cổng đóng)
- Test: `backend/tests/llm/test_planner.py`, `backend/tests/api/test_chat_modular.py`

**Interfaces:**
- Produces: `needs_planner(question: str, history: list[dict]) -> bool`. True khi có lượt user trước (planner đang thay `condense`), hoặc câu hỏi nêu ≥ 2 mốc thời gian (`extract_as_ofs`), hoặc ≥ 2 tham chiếu văn bản/Điều khác nhau (`extract_refs`), hoặc có từ khóa so sánh ("so sánh", "khác nhau", "khác gì", "giữa … và"), hoặc ≥ 2 dấu hỏi, hoặc dài hơn 220 ký tự. Còn lại False.
- Consumes: `extract_as_ofs`, `extract_refs`, `make_plan`.

- [x] **Step 1: Viết test hỏng**
  - `test_needs_planner_signals`: mỗi tín hiệu trên có một câu ví dụ → True; một câu đơn kiểu "Nghỉ thai sản được bao nhiêu tháng?" → False.
  - `test_needs_planner_follow_up_turn`: có history user → True.
  - `test_gate_closed_skips_planner` (chat): `PLANNER_ENABLED=1`, `PLANNER_GATE=1`, câu đơn → `make_plan` không được gọi, luồng giống `PLANNER_ENABLED=0` (cùng truy vấn truyền vào `retrieve`, không có bước `plan`).
  - `test_gate_open_runs_planner`: câu so sánh → `make_plan` được gọi.
- [x] **Step 2: Chạy, xác nhận hỏng.**
- [x] **Step 3: Cài đặt** `needs_planner` thuần hàm, không I/O. Ngưỡng 220 ký tự và danh sách từ khóa là hằng ở đầu file (có comment `shortcut:` vì là luật cố định).
- [x] **Step 4: Đo cổng trên golden dev (v1+v2+v3), không gọi mạng.** Thêm `test_gate_on_golden_dev` đọc golden, coi `multi_hop|compare|temporal` là dương: recall của cổng ≥ 0,8 và tỷ lệ câu `single|numeric|unanswerable|out_of_domain` bị mở cổng ≤ 0,3. Nếu không đạt, sửa luật rồi **kiểm tra lại bằng phần v3 dev** (không dùng v3 để viết luật). Ghi bảng nhầm lẫn vào ABLATION.md.
- [x] **Step 4b: Nhãn thực nghiệm theo Adaptive-RAG (sau Task 23, không gọi mạng).** Từ `p3_off_a` và `p3_on_v3`, gán mỗi câu có nhãn Điều: "đơn giản" nếu baseline đã đạt `citation_recall == 1` (hòa thì coi là đơn giản), "phức tạp" nếu chỉ cấu hình planner đạt. Báo: tỷ lệ câu phức tạp bị cổng đóng (định tuyến sai; mốc tham chiếu của paper là khoảng 31%), tỷ lệ câu đơn giản bị mở cổng, theo từng loại. Cổng không đạt cả hai mốc (type và thực nghiệm) thì ghi vào ABLATION.md và coi cổng là không có bằng chứng. Không có tầng "không truy hồi".
- [x] **Step 5: Chạy test xanh + ruff + pyright; commit** `feat(chat): complexity gate for planner (off by default)`.

---

### Task 25: Planner trả n < 2 thì rơi về đường baseline

**Files:**
- Modify: `backend/app/config.py` (`PLANNER_N1_FALLBACK: bool = False`)
- Modify: `backend/app/api/chat.py` (`build_plan`)
- Test: `backend/tests/api/test_chat_modular.py`

**Hành vi:** khi bật và `len(qplan.sub_questions) < 2`: coi như không có `qplan` (không viết lại bằng `legal_query`, không khối "Các ý", không bước `plan`, không `sub_questions` trong meta). Truy vấn tìm kiếm là câu gốc ở lượt 1, là `qplan.standalone` từ lượt 2 (thay cho `condense`, tiết kiệm một lần gọi).

- [x] **Step 1: Viết test hỏng**
  - `test_n1_fallback_matches_planner_off_turn1`: planner trả 1 câu con, turn 1 → `retrieve` được gọi một lần với câu gốc; messages cho LLM không có "Các ý cần trả lời"; `steps` không có `plan`.
  - `test_n1_fallback_uses_standalone_on_followup`: turn 2 → `retrieve` nhận `standalone`; `condense_messages` không được gọi.
  - `test_n1_fallback_planner_failure_equals_off`: `make_plan` trả None → kết quả giống hệt `PLANNER_ENABLED=0`.
  - `test_n2_unaffected`: planner trả 2 câu con → vẫn đi `_modular_candidates`.
- [x] **Step 2: Chạy, xác nhận hỏng.**
- [x] **Step 3: Cài đặt** trong `build_plan`, ngay sau khi có `qplan`: nhánh `if qplan and n1_fallback and len(qplan.sub_questions) < 2:` đặt `search_q` rồi `qplan = None`.
- [x] **Step 4: Chạy test xanh + ruff + pyright; commit** `feat(chat): fall back to baseline path when planner returns one sub-question`.

---

### Task 25A: Giữ câu hỏi gốc làm một truy vấn ở đường n ≥ 2

**Cơ sở:** Question Decomposition for RAG (§3.1) luôn giữ câu hỏi gốc trong tập truy vấn để không mất hiệu năng baseline. `_modular_candidates` hiện dùng `subs` thay cho câu hỏi gốc khi n ≥ 2 (câu gốc chỉ được dùng để ghim ID nêu rõ).

**Files:**
- Modify: `backend/app/config.py` (`PLANNER_KEEP_ORIGINAL: bool = False`)
- Modify: `backend/app/api/chat.py` (`_modular_candidates`)
- Test: `backend/tests/api/test_chat_modular.py`

**Hành vi:** khi bật và n ≥ 2: `queries = [plan.standalone, *subs]` (bỏ trùng, giữ thứ tự), vẫn tuân `MAX_RETRIEVE_CALLS`; `merge_slots` cho câu gốc một chỗ như các câu con. Bước `search` ghi đúng số truy vấn thực chạy.

- [x] **Step 1: Viết test hỏng**
  - `test_keep_original_adds_standalone_query`: planner trả 2 câu con → `retrieve_many` nhận 3 truy vấn, truy vấn đầu là `standalone`.
  - `test_keep_original_dedups_and_respects_cap`: `standalone` trùng một câu con thì không thêm; tổng số lần gọi không vượt `MAX_RETRIEVE_CALLS` với 3 mốc ngày.
  - `test_keep_original_off_unchanged`: tắt thì giống hệt hành vi cũ.
  - `test_keep_original_not_applied_n1`: n < 2 không đổi.
- [x] **Step 2: Chạy, xác nhận hỏng; Step 3: cài đặt; Step 4: chạy xanh + ruff + pyright.**
- [x] **Step 5: Commit** `feat(chat): keep the original question as a query on the multi-subquestion path`.

---

### Task 26: Tự gắn thẻ nguồn cho Điều đã được nêu tên

**Nguồn gốc ý tưởng:** của riêng dự án. CaLF và KONVENS chỉ đo tinh chỉnh, không có kỹ thuật lúc suy luận. Tài liệu phải nói rõ điều này.

**Files:**
- Modify: `backend/app/llm/citations.py` (thêm `infer_citations`)
- Modify: `backend/app/config.py` (`CITE_INFER: bool = False`)
- Modify: `backend/app/api/chat.py` (`event_stream`)
- Test: `backend/tests/llm/test_prompt.py (check_citations đang được test ở đây; thêm test mới cùng file hoặc tạo backend/tests/llm/test_citations.py)`, `backend/tests/api/test_tracing_and_stream.py`

**Interfaces:**
- Produces: `infer_citations(answer: str, sources: list[SourceDoc]) -> list[str]`. Trả `[]` nếu câu trả lời đã có thẻ `[S#]` hợp lệ hoặc là câu từ chối. Ngược lại: với mỗi "Điều N" trong văn xuôi, nếu **đúng một** nguồn không phải phụ lục có `article == N` thì lấy `sid` của nó; giữ thứ tự xuất hiện, bỏ trùng.
- `event_stream`: khi `CITE_INFER` bật, `plan.mode == "rag"` và `infer_citations` khác rỗng, phát thêm `text-delta` `"\n\nCăn cứ: [S2, S4]"` trước `text_end`; thêm `meta["cite_inferred"] = True`.

- [x] **Step 1: Viết test hỏng**
  - `test_infer_unique_article`: câu nêu "Điều 31", chỉ `S2` mang số 31 → `["S2"]`.
  - `test_infer_skips_ambiguous`: hai nguồn cùng số Điều → không gắn.
  - `test_infer_noop_when_already_cited` và `test_infer_noop_on_refusal`.
  - `test_stream_appends_inferred_tag_before_text_end` và `test_stream_no_append_when_flag_off`.
- [x] **Step 2: Chạy, xác nhận hỏng.**
- [x] **Step 3: Cài đặt** dùng lại regex `_ARTICLE` và `is_appendix_id` có sẵn; không gọi LLM.
- [x] **Step 4: Chạy test xanh + ruff + pyright; commit** `feat(chat): infer source tags for unambiguously named articles`.
- Ghi chú đo: so sánh kèm citation_precision. Tài liệu phải nói rõ thẻ nào là tự gắn.

---

### Task 27: Kiểm tra đủ căn cứ ở vùng biên trước khi trả lời

**Tiền lệ trong tài liệu: không có.** Controlling Risk of RAG không dùng ngưỡng điểm truy hồi và không có quy trình hiệu chỉnh; LIT-RAGBench không đưa ngưỡng hay prompt. Module này là thực nghiệm của dự án: hiệu chỉnh `margin` chỉ trên dev, đo cả hai chiều (bắt thêm câu không trả lời được, và từ chối nhầm câu có đáp án, đặc biệt nhóm multi_hop có thực thể ẩn, nơi LIT-RAGBench thấy mô hình nhỏ hay từ chối). Ghi 5 dòng vào `docs/research/` về những điều trên.

**Files:**
- Modify: `backend/app/llm/citations.py` (thêm `in_borderline_zone`)
- Modify: `backend/app/config.py` (`SUFFICIENCY_MARGIN: float = 0.0`; 0 = tắt)
- Modify: `backend/app/api/chat.py` (`build_plan`, cả hai đường truy hồi)
- Test: `backend/tests/llm/test_prompt.py (check_citations đang được test ở đây; thêm test mới cùng file hoặc tạo backend/tests/llm/test_citations.py)`, `backend/tests/api/test_chat_modular.py`

**Interfaces:**
- Produces: `in_borderline_zone(candidates: list[Candidate], tau: float, margin: float) -> bool`: True khi có điểm rerank và `tau <= max < tau + margin`. Khi True (và online, margin > 0), `build_plan` gọi `grade(gw, [search_q], docs)` có sẵn (timeout 10 s); nếu `g is not None and g.missing == [0]` thì từ chối, thêm bước `{"step": "check", "detail": "Nguồn chưa đủ để trả lời"}`. `g is None` (lỗi/timeout) giữ nguyên là trả lời.
- Consumes: `grade`, `should_refuse`, `Candidate.rerank`.

- [x] **Step 1: Viết test hỏng**
  - `test_borderline_zone_bounds`: max = tau → True; max = tau + margin → False; không rerank → False.
  - `test_sufficiency_refuses_when_grader_says_missing`; `test_sufficiency_answers_when_grader_none` (timeout); `test_sufficiency_skipped_outside_zone` (grader không được gọi); `test_sufficiency_off_by_default`.
  - **Chiều ngược (over-abstention):** `test_sufficiency_answers_when_covered` (grader trả `missing=[]` → vẫn trả lời).
- [x] **Step 2: Chạy, xác nhận hỏng.**
- [x] **Step 3: Cài đặt.** Chọn `margin` từ điểm `score` đã ghi ở Task 23: quét margin trên dev (28 câu `unanswerable`, hơn 90 câu có đáp án), chọn giá trị tối đa hóa `refusal_correct` của câu `unanswerable` sao cho câu có đáp án không bị từ chối thêm (đo riêng nhóm multi_hop). Với mỗi margin báo ba số: tỷ lệ câu không trả lời được bị bắt, tỷ lệ câu có đáp án bị từ chối nhầm, số câu rơi vào vùng biên (chi phí gọi grader thêm). Ghi bảng quét vào ABLATION.md. Không có margin nào thỏa thì ghi "không đạt" và bỏ module. Biến thể "sinh lại câu trả lời rồi so sánh" (CF-quality) không làm: gấp đôi độ trễ.
- [x] **Step 4: Chạy test xanh + ruff + pyright; commit** `feat(chat): grader sufficiency check in the borderline rerank zone`.

---

### Task 28 (có điều kiện): `answer_v4` — BỎ QUA: luật 14 vô hại, cited=0 chỉ 1,7%, không cần prompt mới.

**Chỉ làm khi** Task 23 cho thấy luật 14 gây hồi quy, hoặc sau Task 26 vẫn còn > 2% câu không từ chối mà `cited = 0`.

**Files:**
- Create: `backend/app/llm/prompts/answer_v4.md` (bản sao `answer_v3.md`; luật 14 thu hẹp: chỉ trả lời ý có căn cứ, ý không có thì nói không tìm thấy, không suy đoán; thêm luật: câu nào nêu quy định cụ thể phải kết thúc bằng `[S#]`, không nhắc "Điều N" mà thiếu thẻ; và, theo KONVENS 2024 (mô hình 7B viết dài và trích nhiều nguồn phân biệt hơn GPT-3.5), trả lời ngắn gọn và chỉ trích nguồn thật sự dùng; đây là giả thuyết cần đo, đo kèm citation_precision và độ dài câu trả lời)
- Modify: `backend/app/config.py` (không đổi mặc định; chọn bằng `ANSWER_PROMPT=answer_v4`)
- Test: `backend/tests/llm/test_prompt.py`

- [-] **Step 1: Test hỏng** `test_answer_v4_loads_and_has_citation_rule`: `ANSWER_PROMPT=answer_v4` nạp được, chứa chuỗi `"[S#]"` và không chứa nguyên văn luật 14 cũ.
- [-] **Step 2: Chạy, xác nhận hỏng; Step 3: viết file; Step 4: chạy xanh.**
- [-] **Step 5: Commit** `feat(prompt): answer_v4 narrowed sub-question rule and per-claim tags`. Không sửa `answer_v2/v3`.

---

### Task 29 (có điều kiện): mở rộng ngược theo tham chiếu chéo, xen kẽ xuôi/ngược — BỎ QUA: trần recall 0,067 < 0,15 nên mở rộng không thể đạt tiêu chí.

**Cơ sở (JAIC, luật ITE):** mở rộng ngược đạt Full-Hit 0,925, mở rộng xuôi một mình không hơn baseline, 2 bước không hơn 1 bước. Trong code hiện tại `ref_neighbors` có (a) xuôi mọi quan hệ và (b) ngược **chỉ** `rel = 'details'`; `expand` lại ghép `[xuôi] + [ngược]` rồi cắt `[:max_extra]`, nên khi quá giới hạn thì Điều ngược bị cắt trước. Không làm 2 bước.

**Chỉ làm khi** số ở Task 23 Step 5 ≥ 0,15 (nếu < 0,15 thì trần cải thiện nhỏ hơn nhiễu; ghi "bỏ qua, trần thấp" vào ABLATION.md).

**Files:**
- Modify: `backend/app/retrieval/expand.py` (`ref_neighbors`: mở rộng ngược cho `rel in ('details','cites')`; `expand`: xen kẽ xuôi/ngược trước khi cắt)
- Modify: `backend/app/config.py` (`EXPAND_REVERSE_CITES: bool = False`, `EXPAND_INTERLEAVE: bool = False`; `EXPAND_MAX_EXTRA` giữ nguyên, quét 4/6/8 bằng env)
- Test: `backend/tests/retrieval/test_expand.py` (Postgres tạm, `scripts/test-db.sh`)

**Hành vi:** khi `EXPAND_REVERSE_CITES` bật, một Điều khác có dòng `legal_refs` quan hệ `cites` trỏ vào parent được thêm như `details` đang làm (vẫn lọc theo hiệu lực tại `as_of`). Khi `EXPAND_INTERLEAVE` bật, danh sách thêm là xuôi và ngược xen kẽ (xuôi đầu, ngược đầu, xuôi hai, …), bỏ trùng, rồi mới cắt theo `max_extra`. Cả hai tắt thì giống hệt hiện tại.

- [-] **Step 1: Test hỏng:**
  - `test_reverse_cites_adds_citing_article` (B cite A; parent là A → có B khi bật, không có khi tắt).
  - `test_reverse_cites_respects_effectivity` (B hết hiệu lực tại `as_of` → không thêm).
  - `test_interleave_keeps_reverse_under_cap` (3 xuôi + 2 ngược, `max_extra=4` → có ít nhất một ngược; tắt thì không).
  - `test_expand_flags_off_unchanged`.
- [-] **Step 2: Chạy hỏng; Step 3: cài đặt; Step 4: chạy xanh** (`bash scripts/test-db.sh` trước).
- [-] **Step 5: Nhánh đối chứng cùng số lượng (theo thiết kế của JAIC, chạy ở Task 30):** `p3_refs_ctrl` = cấu hình tham chiếu nhưng thay phần đoạn thêm bằng cùng số đoạn kế tiếp trong danh sách RRF (`EXPAND_MAX_EXTRA=0` kèm tăng số ứng viên cha thêm bằng số đó). Mở rộng chỉ được giữ khi vượt nhánh đối chứng; nếu bằng thì tác dụng là do nhiều đoạn hơn, không phải do cấu trúc. Lưu ý ngân sách ngữ cảnh 15 000 ký tự của `build_messages`: thêm nhiều đoạn có thể bị cắt, ghi số đoạn thực sự vào prompt.
- [-] **Step 6: Commit** `feat(retrieval): optional reverse cites expansion and interleaved cap`.

---

### Task 30: Chạy từng module, ghép, chốt `[USER Kaggle]`

**Mục đích:** có bằng chứng cho từng module và tổ hợp, rồi chốt mặc định.

**Các lượt (dev v1+v2+v3; tham chiếu `R` = `p3_on_v3` từ Task 23, "do no harm" = `p3_off_a`):**

| Nhãn | Cấu hình bật thêm lên `R` |
|---|---|
| `p3_gate` | `PLANNER_GATE=1` |
| `p3_n1` | `PLANNER_N1_FALLBACK=1` |
| `p3_cite` | `CITE_INFER=1` |
| `p3_suff` | `SUFFICIENCY_MARGIN=<margin Task 27>` |
| `p3_v4` (nếu có Task 28) | `ANSWER_PROMPT=answer_v4` |
| `p3_keeporig` | `PLANNER_KEEP_ORIGINAL=1` |
| `p3_refs` (nếu có Task 29) | `EXPAND_REVERSE_CITES=1 EXPAND_INTERLEAVE=1`, quét `EXPAND_MAX_EXTRA` 4/6/8 |
| `p3_refs_ctrl` (nếu có Task 29) | đối chứng cùng số lượng (Task 29 Step 5) |
| `p3_combo` | mọi module đã qua quy tắc giữ ở các lượt riêng |

Có thể bỏ một lượt riêng khi hai lượt trước đã chứng tỏ module vô dụng hoặc có hại (ghi lý do). Nếu `p3_combo` kém module tốt nhất một mình, ghép lại theo thứ tự tham lam và chạy lại một lần.

**Files:**
- Modify: `backend/app/config.py`, `backend/app/api/chat.py`, ... (xóa công tắc và code của module thua; đặt mặc định cho module thắng)
- Modify: `eval/results/ABLATION.md` (mục "Phase 3: từng module và tổ hợp"), `eval/results/answers_p3_*`, `compare_p3_*.md`
- Test: bộ test backend đầy đủ

- [x] **Step 1 `[USER]`:** bật Kaggle và Docker; khởi động 3 câu trước mỗi lượt.
- [x] **Step 2:** chạy các lượt riêng, `--compare` với `R` và với `p3_off_a`; lập bảng module × chỉ số đích × chỉ số bảo vệ (theo loại câu) kèm CI95 và nhiễu.
- [x] **Step 3:** áp **quy tắc giữ module** (Global Constraints). Ghi quyết định từng module vào ABLATION.md.
- [-] **Step 4:** chạy `p3_combo`; nếu kém module tốt nhất một mình thì thu hẹp tổ hợp. (Không chạy: không module nào qua quy tắc giữ, xem ABLATION.md.)
- [x] **Step 5:** xóa công tắc và code của module bị bỏ (kèm test của chúng); đặt mặc định cho module giữ; quyết định lại `PLANNER_ENABLED` theo dữ liệu (ghi rõ nếu mặc định đổi). Biến `PLANNER_ENABLED=0` trên Vercel là việc của người dùng.
- [x] **Step 6:** `cd backend && uv run pytest -q && uv run ruff check . && uv run pyright`; commit `chore(config): phase 3 defaults from dev ablation`.

---

### Task 31: Test giữ kín v3 một lần, tài liệu, PR `[USER Kaggle]`

**Files:**
- Create: `eval/results/answers_p3_final_test3_<ngày>.json` (+ `.questions.jsonl`, không commit), `answers_p3_baseline_test3_<ngày>.json`, `answers_p3_final_test12_<ngày>.json` (test v1+v2, ghi nhãn "đã xem"), `compare_p3_final_test3.md`
- Modify: `eval/results/ABLATION.md` ("Phase 3: test"), `docs/adr/0009-*.md` (quyết định và hệ quả), `docs/architecture.md`, `README.md`, `README.vi.md`, `docs/PROGRESS.md`, `frontend/src/components/about/eval-results.tsx` (+ test), plan này (tick)

- [x] **Step 1 `[USER]`:** bật Kaggle, Docker, khởi động 3 câu.
- [x] **Step 2:** **một lần** mỗi lượt, `--split test`: (a) cấu hình cuối trên v1+v2+v3; (b) baseline (`PLANNER_ENABLED=0`) trên v3 (baseline chưa bao giờ được chỉnh, nên chạy sau cũng công bằng). Dùng `--resume` khi bị ngắt. Không chạy lại vì kết quả xấu.
- [x] **Step 3:** `--compare` baseline với cấu hình cuối. Chấm theo bảng tiêu chí §5.4 (7 hàng) cho **test v3** là kết quả giữ kín; số của test v1+v2 ghi riêng với nhãn "đã xem".
- [x] **Step 4:** viết ABLATION.md, ADR 0009, README (EN/VI khớp số), trang giới thiệu (bảng tĩnh khớp ABLATION), `PROGRESS.md`. Mọi số có file JSON; mọi số suy ra có nhãn. Kết quả không đạt vẫn ghi đầy đủ.
- [x] **Step 5:** `cd backend && uv run pytest -q && uv run ruff check . && uv run pyright`; `cd frontend && pnpm lint && pnpm typecheck && pnpm test && pnpm build`; dán output.
- [ ] **Step 6 `[USER]`:** hỏi người dùng có push và mở PR không. Nếu có: `git push -u origin feat/modular-rag-phase3`, `gh pr create`, theo dõi `ci-ok`. Không tự merge trừ khi người dùng yêu cầu rõ.
- [ ] **Step 7:** dọn thư mục làm việc subagent; tắt Kaggle và Docker `rag-pg`.

---

## Self-review

- **Phủ phương án:** (1) Task 21, 23; (2) Task 24, 25, 25A; (3) Task 26 (+ Task 28 khi cần); (4) Task 27; (5) Task 29; kết hợp: Task 30. Công suất thống kê và tập giữ kín: Task 22, 31.
- **Điểm đã sửa so với phần nghiên cứu ban đầu:** ablation "2×2" thực chất 3 ô (planner tắt thì v2 ≡ v3); cần công tắc `ANSWER_PROMPT` (Task 21) nên không phải "không cần code mới"; LIT-RAGBench không bàn trích dẫn và không có Qwen3-8B; Controlling Risk không dùng ngưỡng điểm truy hồi; bài JAIC cho thấy 2 bước không có lợi và phần lợi nằm ở hướng ngược, nên Task 29 đổi từ "2 bước" sang "ngược + xen kẽ".
- **Độ tin cậy nguồn:** CaLF, KONVENS, JAIC đọc từ PDF trích bằng `pdftotext` (bảng KONVENS Table 2 bị lệch cột, chỉ dùng số trong văn bản); Adaptive-RAG chỉ đọc nguyên văn tới Bảng 2, các số độ chính xác bộ phân loại lấy từ bản tóm tắt; số liệu JAIC (n = 40, p = 0,059) và Controlling Risk (hai bộ dữ liệu dữ kiện) đều không đủ mạnh để coi là bằng chứng cho dự án, chỉ là gợi ý thiết kế. Mọi module vẫn phải qua quy tắc giữ ở Task 30.
- **Rủi ro còn lại:** Task 24 dùng heuristic, có thể không đạt ngưỡng cổng; Task 27 phụ thuộc vào chênh điểm rerank giữa câu có và không có đáp án; mục tiêu multi_hop + compare ≥ +0,15 có thể vẫn không đạt, và đó là kết quả hợp lệ.
- **Quy mô ước tính:** mỗi lượt eval dev khoảng 1 giờ; Task 23 khoảng 4 giờ máy, Task 30 khoảng 6–8 giờ máy, Task 31 khoảng 3 giờ máy. Phần code mỗi task khoảng 1–2 giờ cho subagent.
