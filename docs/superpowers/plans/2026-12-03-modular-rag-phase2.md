# Modular RAG: Phase 2 (đo, chốt, tài liệu) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development. Implementer và reviewer subagent chạy model **sonnet**. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:**
- Đo từng module bằng ablation trên dev và chốt giá trị mặc định.
- Chạy test **một lần**, đối chiếu với tiêu chí nhận ở spec §5.4.
- Cập nhật tài liệu và sơ đồ cho đúng kiến trúc mới, mở PR.

**Architecture:** Không thêm tính năng. Chỉ chạy eval qua backend local với các công tắc env `PLANNER_ENABLED` / `CORRECT_MAX_ROUNDS`, sau đó ghi kết quả và cập nhật tài liệu.

**Tech Stack:** `rag_pipelines.eval.answer_eval` (có `--compare` từ Phase 0), backend local, gateway Kaggle.

**Spec:** `docs/superpowers/specs/2026-12-03-modular-rag-design.md` (§5.4, §7). Phase 0 và Phase 1 phải xong và xanh.

## Global Constraints

- Chỉnh và chọn cấu hình trên **dev**. **Test chỉ chạy một lần**, với cấu hình cuối. Không chỉnh gì sau khi đã thấy số test.
- Không sửa prompt hay code để "vượt" một câu test cụ thể.
- Mọi con số đưa vào README hay ABLATION phải có file JSON kết quả đi kèm trong `eval/results/`, và có khoảng tin cậy bootstrap khi so sánh.
- Kết quả không đạt tiêu chí vẫn là kết quả hợp lệ. Khi đó ghi rõ lý do, không giấu.
- README có hai bản, tiếng Anh (`README.md`, mặc định) và tiếng Việt (`README.vi.md`), nội dung số liệu phải khớp nhau.
- Commit trên `feat/modular-rag`. Push và mở PR chỉ ở Task 20, và chỉ sau khi người dùng đồng ý.
- Bước `[USER]`: dừng, nói rõ cần bật gì, chờ xác nhận.

## Review Focus

1. **Chạy test nhiều lần rồi chọn lần đẹp nhất**: cấm. Mỗi cấu hình cuối chỉ có một file `*_test.json`.
2. **So sánh hai file khác golden hoặc khác split**: `--compare` chỉ ghép theo `id`. Kiểm `n cặp` trong output đúng bằng số câu kỳ vọng (dev v1 + v2 = 40 + 20).
3. **TTFT bị đo khi Kaggle vừa khởi động** (cache lạnh): chạy 3 câu khởi động, không ghi, trước mỗi lượt eval.
4. **Số liệu README lệch với ABLATION**: Task 19 có bước đối chiếu.
5. **Đổi mặc định công tắc mà quên test**: Task 18 chạy lại bộ test backend sau khi đổi.

---

### Task 18: Ablation trên dev và chốt mặc định `[USER Kaggle]`

**Đọc trước:**
- `docs/runbook-eval.md`: chạy backend local và `answer_eval`.
- `eval/results/ABLATION.md`: mục "Phase 0", lấy baseline `baseline_t0_dev_r1/r2`.
- `backend/app/config.py`: `Settings.PLANNER_ENABLED`, `CORRECT_MAX_ROUNDS`.

**Files:**
- Create: `eval/results/answers_modular_{planner,full}_dev.json` và các file markdown đi kèm
- Modify: `eval/results/ABLATION.md`, có thể cả `backend/app/config.py` (giá trị mặc định)

**Ba cấu hình (dev, golden v1 + v2):**

| Tên | Env | File |
|---|---|---|
| baseline | `PLANNER_ENABLED=0` | đã có: `answers_baseline_t0_dev_r1.json` |
| planner | `PLANNER_ENABLED=1 CORRECT_MAX_ROUNDS=0` | `answers_modular_planner_dev.json` |
| full | `PLANNER_ENABLED=1 CORRECT_MAX_ROUNDS=1` | `answers_modular_full_dev.json` |

- [x] **Step 1 `[USER]`:** Báo người dùng bật Kaggle và đặt `LLM_BASE_URL`, `LLM_API_KEY`. Chờ xác nhận.
- [x] **Step 2:** Với từng cấu hình `planner` và `full`:
  - khởi động backend local với env tương ứng;
  - gửi 3 câu khởi động (không ghi);
  - chạy `answer_eval --golden ../eval/golden/v1.jsonl ../eval/golden/v2.jsonl --split dev --label modular_<tên>_dev`.
- [x] **Step 3:** Chạy `answer_eval --compare` cho các cặp: baseline → planner, planner → full, baseline → full. Lưu markdown.
- [x] **Step 4: Chốt mặc định**
  - `PLANNER_ENABLED`: giữ `True` nếu baseline → planner có Δ `citation_recall` trên (multi_hop + compare) > 0 **và** `single` giảm không quá 0,03. Ngược lại đặt `False`.
  - `CORRECT_MAX_ROUNDS`: giữ `1` nếu planner → full có Δ `citation_recall` (multi_hop + compare) > 0 **và** TTFT p95 dev ≤ 45 s. Ngược lại đặt `0`.
  - Nếu Phase 0 kết luận lỗi chủ yếu nằm ở **sinh** (generation_recall thấp), ghi kèm `generation_recall` trước và sau để thấy answer_v3 có giúp không.
- [x] **Step 5:** Nếu đổi mặc định thì sửa `config.py`, chạy `cd backend && uv run pytest -q` (xanh), rồi commit `chore(config): modular defaults from dev ablation`.
- [x] **Step 6:** Thêm vào `ABLATION.md` mục "Modular RAG: dev". Nội dung gồm:
  - bảng 3 cấu hình × (citation_precision, citation_recall, context_recall, generation_recall, numeric_match, refusal_accuracy) theo nhóm `all`, `single`, `multi_hop`, `compare`;
  - Δ kèm CI95;
  - TTFT p50/p95 và tổng p50/p95;
  - số lần `correct_action` = `follow_refs` / `search` / `none`, lấy từ trace meta nếu có, nếu không thì bỏ;
  - quyết định mặc định và lý do.
- [x] **Step 7:** `git add eval/results && git commit -m "eval: modular RAG dev ablation"`

---

### Task 19: Chạy test một lần và kiểm tiêu chí nhận `[USER Kaggle]`

**Files:**
- Create: `eval/results/answers_modular_final_test.json` cùng file markdown
- Modify: `eval/results/ABLATION.md`

- [x] **Step 1:** Backend local với **mặc định đã chốt** (không đặt env công tắc). Gửi 3 câu khởi động, rồi chạy `answer_eval --golden v1 v2 --split test --label modular_final_test` **một lần**.
- [x] **Step 2:** `answer_eval --compare answers_baseline_t0_test.json answers_modular_final_test.json --markdown eval/results/compare_final_test.md`
- [x] **Step 3:** Điền bảng tiêu chí nhận vào `ABLATION.md` (mục "Modular RAG: test"):

| Tiêu chí (spec §5.4) | Ngưỡng | Kết quả | Đạt? |
|---|---|---|---|
| citation_recall multi_hop + compare | Δ ≥ +0,15 và CI95 > 0 | | |
| single / numeric / refusal / injection | không giảm quá 0,03 | | |
| TTFT p95 (local) | ≤ 45 s | | |
| TTFT p50 câu `single` | tăng ≤ 6 s so với baseline | | |

- [x] **Step 4:** Viết một đoạn kết luận ngắn (3–5 câu): đạt hay không, module nào đóng góp, lỗi còn lại điển hình (2 câu ví dụ, nêu `id`). Báo người dùng có thể tắt Kaggle.
- [x] **Step 5:** `git add eval/results && git commit -m "eval: modular RAG final test run"`

---

### Task 20: Tài liệu, sơ đồ, README, PR

**Đọc trước:**
- `docs/architecture.md`.
- `docs/adr/0003-plain-python-no-langchain.md` và `0004-regex-refs-over-graphrag.md`: theo khuôn ADR sẵn có, ADR mới đánh số `0008`.
- `docs/diagrams/architecture-diagram.tsx`, `docs/diagrams/eval-results.tsx`, `frontend/src/components/about/` (`ArchitectureDiagram`, `EvalResults`).
- `README.md` mục Evaluation (khoảng dòng 158–175) và phần tương ứng trong `README.vi.md`.
- `docs/PROGRESS.md`, `docs/superpowers/plans/2026-12-03-modular-rag*.md` (để tick).

**Files:**
- Create: `docs/adr/0008-modular-rag-bounded-corrective-loop.md`
- Modify: `docs/architecture.md`, `frontend/src/components/about/*` (sơ đồ và số eval), `docs/diagrams/*.tsx` nếu là nguồn của component, `README.md`, `README.vi.md`, `docs/PROGRESS.md`, `eval/results/ABLATION.md` (liên kết chéo)

- [x] **Step 1: ADR 0008.** Gồm:
  - Bối cảnh: số liệu Phase 0, gồm baseline temp 0 và kết luận truy hồi hay sinh.
  - Quyết định: hướng A với planner, merge có giữ chỗ, grader, một vòng correct, `data-steps`.
  - Phương án bị loại: B (agent ReAct) vì khả năng nhiều lượt của 8B, lỗi parse tool của llama.cpp và ngân sách 100 s; C vì vẫn là Advanced RAG.
  - Hệ quả: độ trễ đo được, công tắc ablation, giá trị mặc định đã chốt.
  - Liên kết spec, plan và `ABLATION.md`.
- [x] **Step 2: `docs/architecture.md`.** Thay mô tả pipeline tuyến tính bằng sơ đồ luồng của spec §5.3 (dạng text hoặc mermaid nếu file đang dùng mermaid). Ghi rõ đường offline không đổi.
- [x] **Step 3: Sơ đồ trên trang Giới thiệu.** Cập nhật component sơ đồ kiến trúc: thêm các khối Planner, Grader/Correct và nhánh có điều kiện. Cập nhật `EvalResults` bằng số test cuối (có CI). Dùng skill `hallmark` cho phần hình. Chạy `cd frontend && pnpm lint && pnpm typecheck && pnpm test && pnpm build`, kỳ vọng xanh.
- [x] **Step 4: README (EN và VI).**
  - Mục kiến trúc: "Modular RAG: LLM query planner, per-sub-question retrieval with slot reservation, coverage grader and one bounded corrective round (follow statute cross-references or re-search)".
  - Mục Evaluation: thay dòng retrieval cũ bằng số mới (test, có n và CI). Giữ câu "Known weaknesses" nhưng cập nhật cho đúng.
  - Nếu tiêu chí nhận không đạt, nói thẳng.
- [x] **Step 5: Đối chiếu số liệu.** Mọi con số mới trong README EN, README VI, `EvalResults` và `ADR 0008` phải khớp `ABLATION.md`. Grep từng số, liệt kê nguồn cho từng số trong mô tả PR.
- [x] **Step 6:** Tick `- [x]` cho các step đã xong trong ba file plan phase. Thêm mục "Cập nhật 2026-12-xx (Modular RAG)" vào `docs/PROGRESS.md`.
- [x] **Step 7:** Chạy toàn bộ lệnh kiểm tra chuẩn (backend, pipelines, frontend), dán output tóm tắt. Rồi `git commit -am "docs: modular RAG architecture, ADR 0008, README"`.
- [ ] **Step 8 `[USER]`:** Hỏi người dùng có đồng ý push và mở PR không. Nếu đồng ý:
  - `git push -u origin feat/modular-rag`;
  - `gh pr create`: tiêu đề "Modular RAG: planner, slot-reserving retrieval, bounded corrective loop"; thân PR gồm tóm tắt, bảng tiêu chí nhận, liên kết ABLATION/ADR và cách kiểm (lệnh test);
  - theo dõi `ci-ok`. Không tự merge.

## Kết thúc Phase 2

Báo người dùng bốn thứ: link PR, bảng tiêu chí nhận (đạt hoặc không), giá trị mặc định đã chốt, và những gì chưa làm (ví dụ: hướng B có thể xây trên các module hiện có).
