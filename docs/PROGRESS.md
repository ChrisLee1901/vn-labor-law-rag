# Tiến độ dự án (cập nhật 2026-12-02)

Nguồn chi tiết: plan `docs/superpowers/plans/2026-11-22-vietnamese-legal-rag.md` (checkbox), checklist cho chủ repo `docs/user-checklist.md`, kết quả spike `docs/spikes.md`. File này chỉ là bản tóm tắt để theo dõi. Không ghi secret, tên miền tunnel hay ID tài khoản ở đây (repo public).

## 1. Hiện trạng một dòng
Production đã chạy: https://vn-labor-law-rag.vercel.app (`/api/health` trả `db: ok`, mô hình ngoại tuyến khi Kaggle tắt). PR #1, #10, #11, #12 đã merge; CD (migrate + deploy) chạy từ `main`. Còn lại: A/B model, Langfuse/Upstash thật, branch protection, video demo, xác minh NĐ 145/2020 (xem mục cuối).

## 2. Đã xong
| Mảng | Nội dung | Trạng thái |
|---|---|---|
| Corpus + schema | 8 văn bản, parser Điều/Khoản/Điểm, chunker (2.496 chunk, ≤450 token), tham chiếu chéo, schema + `hybrid_search` (RRF, as_of) | xong, test xanh |
| Backend (FastAPI) | retrieval, citation check, ngưỡng từ chối, stream AI SDK, rate limit, tracing Langfuse, feedback → score, canned-ready | xong, 300+ test, pyright ratchet 65 |
| Frontend (Next 16) | Chat, Văn bản, Giới thiệu, e2e Playwright, trang lỗi tiếng Việt | xong, 111 test |
| Kaggle | gateway bảo mật, notebook serve (vòng giữ phiên giới hạn 2 giờ), notebook build llama.cpp, spike SSE/ngrok, `scripts/smoke_llm.py` | **chạy live xong, 3 spike ĐẠT** (xem mục 3) |
| CI/CD | `ci.yml` + `ci-ok`, gate eval retrieval, `deploy.yml`, `eval-full.yml`, `keepalive.yml`, spike-deploy, Dependabot | CI xanh trên PR #1; deploy chưa chạy thật |
| Eval | golden 120 câu (dev 40 / test 80), harness retrieval + answer, build-eval cho trang Giới thiệu | code xong; `eval.json` vẫn pending. Số đo mới nhất (golden v1+v2) nằm ở `eval/results/ABLATION.md` |
| Review toàn nhánh | 4 reviewer chia theo khu vực + 1 lượt sửa + 1 lượt re-review + sửa 2 lỗi as_of | xong |
| Repo / hạ tầng | repo GitHub public, PR #1; project Vercel đã tạo và link; Supabase project (org riêng) tạo ở Sydney; ngrok dev domain có sẵn; `VERCEL_TOKEN` trong GitHub Secrets; `DATABASE_URL` (Production + Preview) trong Vercel env | xong |

## 3. Spike live đã xong (2026-11-27)
- **0.2 build llama.cpp (ĐẠT):** `b12651`, CUDA 13.0, 2 x T4; build 34,5 phút nhờ libcuda compat; Qwen3-8B Q5_K_M pp4096 = 1063,6 tok/s, tg256 = 31,8 tok/s (ngưỡng 15); đủ 10 cờ `llama-server`. Dataset gộp `llamacpp-sm75-bin` (chứa cả bin và GGUF) đã tạo; `serve.ipynb` tìm GGUF ở mọi dataset đã gắn.
- **0.3 SSE qua ngrok (ĐẠT):** 150/150 event, không cắt, không dồn cục, 401 khi thiếu/sai token. `pyngrok` phải ghim `7.2.3` (bản 9.x không nhận `domain`).
- **2.3 smoke LLM live (ĐẠT):** TTFT p50 0,77 s, 36,5 tok/s, embed 1024 chiều, rerank đúng thứ tự, tiếng Việt có dấu đúng. `serve.ipynb` đã chạy tới READY.
- Còn lại của mục 0.x: spike Vercel (0.4) và Supabase (0.5) chưa chạy.

## 4. Việc của chủ repo
1. Bật branch protection cho `main` (require PR + check `ci-ok`).
2. Xác minh NĐ 145/2020 trên vbpl.vn; đọc 20 câu mẫu (`review_sample.csv`) và ghi kết quả vào DATASET_CARD.
3. Quay video/GIF demo.
4. Tạo Langfuse và Upstash, đặt key vào Vercel env nếu muốn bật tracing và rate limit.
5. Sau mỗi buổi dùng Kaggle: **Stop session**.

## 5. Việc của trợ lý (không cần chủ repo)
- Task 7.2 (ablation: cờ `--no-breadcrumb` cho ingest, script sinh `ABLATION.md`, biến thể model A/B trong notebook).
- Task 7.3 (`scripts/build_canned.py`, đường trả lời dựng sẵn ở backend + test, nhãn trên UI).
- Task 7.4 (README, ADR, sửa lệch tài liệu còn lại, hạ pyright baseline 65 → 0).
- Chạy thử toàn đường ống với model giả (ingest → export → eval → backend + frontend + answer_eval) để bắt lỗi nối ghép trước khi tốn giờ GPU.
- Sau mỗi kết quả live do chủ repo dán: điền `docs/spikes.md`, tick plan.
- `VERCEL_ORG_ID` / `VERCEL_PROJECT_ID`: đặt vào GitHub Secrets khi chủ repo xác nhận chạy spike Vercel (đặt sớm sẽ làm `deploy-preview` trên PR chạy thật và đỏ). **Đang chờ xác nhận.**

## 6. Quyết định đã chốt
- Kiến trúc: Next.js + FastAPI trên Vercel (Services), LLM/embedder/reranker tự host trên Kaggle qua ngrok, Supabase pgvector. Không dùng API LLM ngoài để sinh câu trả lời.
- Bộ văn bản A (lao động + BHXH + BHTN) trước; bộ B (giao thông) là phase tùy chọn.
- Chỉ 1 project Supabase cho dự án này; index đổi bằng `--index-version` (blue/green). Project Supabase nằm ở **Sydney (`ap-southeast-2`)**, nên region function của Vercel là **`syd1`** (đã đổi trong `vercel.json`, spec và tài liệu).
- Org Supabase riêng `vn-labor-law-rag` (org cũ bị giới hạn 2 project Free của một thành viên khác). Project `exe101` của chủ repo không được đụng tới.
- Lần ingest đầu (`--index-version 1`) cần `--force` (v1 active sẵn nhưng rỗng).
- Golden set do Claude sinh + kiểm chéo độc lập; chỉ báo số liệu trên split `test`.
- Kaggle chỉ bật khi demo/spike; mọi vòng giữ phiên đều có giới hạn thời gian.

## 7. Rủi ro / chưa kiểm chứng
- Vercel Services + `vercel deploy --prebuilt`, khóa `functions` trong `vercel.json`, Hobby 1 region với `syd1`, `--env` kèm `--prebuilt`.
- Qwen3 token/ký tự tiếng Việt so với slot 8.192 token (chưa đo `/tokenize`); `executemany`/`for share` qua pooler 6543 (kiểm ở lần ingest thật).
- Phụ lục địa bàn NĐ 399/2026 không lấy được từ Công báo → từ 01/01/2027 câu hỏi "phường X thuộc vùng nào" thiếu nguồn (đã ghi trong DATASET_CARD, trang Giới thiệu, `legal_docs.yaml`).
- `legal_docs.status` (cột DB) vẫn tĩnh, nhưng API `/api/docs` đã suy ra trạng thái theo ngày (`derive_status`), nên ND293 chuyển "hết hiệu lực" đúng 01/01/2027.
- Chưa đo ảnh hưởng của sửa FTS (bỏ dấu) lên retrieval vì chưa có index đóng băng.
- Cổng Docker 54329 nằm trong dải loại trừ của Windows trên máy dev (agent đã dùng cổng khác qua `TEST_DATABASE_URL`).
- Nợ nhỏ còn trong sổ ghi chép (ledger nội bộ `.superpowers/`, không commit): ~40 mục Minor được phân loại FIX-LATER/WONTFIX.

## 8. Mốc kiểm tra
- PR #1: https://github.com/ChrisLee1901/vn-labor-law-rag/pull/1 — tất cả job `pass` (deploy-preview/prod được bỏ qua do chưa có đủ secret).
- Lịch sử commit gần nhất trên `feat/rag-v1`: `4bbbbae` (kết quả smoke LLM), `3f470e2` (SSE PASS), `98ece74` (GGUF tìm ở mọi dataset), `a9076bc` (kết quả 0.2), `b16caee` (notebook libcuda), `effa2b1` (as_of), `547d0c9` (CI xanh).

## Cập nhật 2026-12-02: ingest thật, eval thật

- Supabase thật: 5 migration + `refusal_tau` đã áp; ingest index v1 (8 văn bản, 2496 chunk, `chunks` 26,3 MB). `eval/index`, `eval/cache`, `eval/baselines/main.json` đã commit.
- (Lịch sử 2026-12-02, golden v1; số hiện hành xem `eval/results/ABLATION.md`) Retrieval (test, n=64): dense hit@1 0,719; hybrid 0,312 (FTS kéo xuống); hybrid_rerank 0,688, recall@5 0,953.
- (Lịch sử 2026-12-02, golden v1 test n=80, đã bị thay bởi baseline n=120 trong ABLATION.md) Answer eval (test, n=80, Qwen3-8B Q5_K_M): citation_precision 0,615, recall 0,570, numeric_match 0,471, refusal_accuracy 0,763, injection 1,0; `multi_hop` yếu nhất (recall 0,08). Chi tiết `eval/results/answers_summary.md`.
- Preview Vercel: Services + `--prebuilt` chạy được; e2e `docs`/`offline` đỏ cho tới khi preview đọc được index (DB giờ đã có dữ liệu, chạy lại là biết).
- 16 câu trả lời dựng sẵn đã lưu. τ từ chối chỉnh 0,35 -> 0,001 trên dev.
- Còn lại: ablation + A/B model (7.2), cải thiện multi_hop và nhánh FTS, spec offline/docs trên preview, video demo (người), Langfuse thật, deploy production (stage G), README có số liệu.

## Cập nhật 2026-12-02 (sau cải thiện)

- Cải thiện trên dev rồi chạy test một lần: precision 0,615 -> 0,707, recall 0,570 -> 0,867, numeric_match 0,471 -> 0,765, refusal_accuracy 0,763 -> 0,987; injection 1,0 -> 0,75 (q037 lọt). Xem `eval/results/ABLATION.md`.
- Thay đổi: `answer_v2.md`, guard chống injection (`backend/app/llm/guard.py`), tắt chặn từ chối bằng điểm rerank (`refusal_tau` = 0, migration `20261202000100`, đã áp lên Supabase thật).
- Chưa làm: A/B model, ablation breadcrumb, đo +1-hop refs, cải thiện multi_hop và FTS. Câu trả lời dựng sẵn sinh bằng v1; chưa sinh lại (prompt hiện tại là `answer_v3`).

## Cập nhật 2026-12-02 (production và giao diện)

- Deploy production chạy qua CD sau khi sửa điều kiện `!cancelled()` (PR #11) và `supabase db push --linked` (PR #10). `NEXT_PUBLIC_SITE_URL` từng bị lặp `https://`, đã sửa; `docs.spec` xanh trên production.
- PR #12: mascot Cú Luật, animation, template chuyển trang.
- Đã xóa file spike (endpoint, workflow, script, test). Workflow `keepalive` chạy tay thành công.
- Chưa làm: A/B model, canned answers sinh lại bằng prompt hiện tại (`answer_v3`), Langfuse/Upstash, branch protection.

## Modular RAG Phase 1

- Đã làm: planner (tách câu hỏi thành các ý + truy vấn pháp lý), truy hồi nhiều truy vấn gộp một pool, grader + 1 vòng correct (tìm lại hoặc theo `legal_refs`), prompt `answer_v3` trả lời từng ý, part `data-steps` và khối "Cách tìm" trên UI.
- Mặc định trong mã: `PLANNER_ENABLED=false`, `CORRECT_MAX_ROUNDS=0` (đổi từ 1 sau ablation dev, xem eval/results/ABLATION.md). Offline không đổi.

## Cập nhật 2026-12-04 (Modular RAG)

- Phase 0 đo lại baseline nhiệt độ 0 (test n=120): citation_recall 0,808; lỗi multi_hop chủ yếu ở bước sinh (context_recall 0,897 so với generation_recall 0,763).
- Ablation dev (n=60): planner làm citation_recall gộp multi_hop + compare 0,767 lên 0,833 (CI95 chứa 0, yếu); vòng correct làm tệ đi (Δ -0,083, CI95 [-0,150, -0,017]) nên `CORRECT_MAX_ROUNDS` mặc định 0.
- Test cuối (chạy một lần, n=120, 0 lỗi): **tiêu chí nhận không đạt, 2/7 hàng**. multi_hop + compare Δ +0,067 (CI95 [-0,008, +0,150], cần >= +0,15); single citation_recall 0,893 xuống 0,714; refusal_accuracy 0,991 xuống 0,948 (unanswerable 0,875 xuống 0,250, n=8); injection 0,75 xuống 0,50 (n=4); TTFT p50 single +8,8 s (giới hạn +6 s). Chỉ numeric và TTFT p95 (17,96 s) đạt. Chi tiết, lịch sử chạy (gián đoạn RAM, sự cố gateway, `--resume`) ở `eval/results/ABLATION.md`; quyết định ở `docs/adr/0008-modular-rag-bounded-corrective-loop.md`.
- Khuyến nghị hiện tại: production chạy với `PLANNER_ENABLED=0` (đã đặt trên Vercel); pipeline modular là thử nghiệm tự chọn bật. Mặc định trong mã đã đổi thành `PLANNER_ENABLED=False` ở Task 30d, theo ablation dev; các nút tinh chỉnh planner/cổng/sufficiency/cite-infer/prompt đã xóa.
- Đã cập nhật: ADR 0008, `docs/architecture.md`, sơ đồ và bảng kết quả trên trang Giới thiệu, README EN và VI.

## Cập nhật 2026-12-09 (Phase 3 Modular RAG, kết thúc)

- Ablation dev tách nguyên nhân và bốn module (`keeporig`, `pv2`, `gate`, `cite`) đều bị bỏ theo quy tắc giữ đặt trước; nhiễu của đường planner bật đã đo (chạy lặp). Bảy công tắc tinh chỉnh đã xóa; `PLANNER_ENABLED=False` mặc định.
- Test v3 giữ kín (một lần mỗi cấu hình, n=68), planner bật so với tắt: 3 hàng §5.4 đạt, 3 không đạt (refusal 0,839 xuống 0,786, `unanswerable` 0,650 xuống 0,450; injection 0,917 xuống 0,750; TTFT p50 single +7,3 s), 1 không đo được (v3 không có multi_hop/compare). Recall +0,056 (CI95 [-0,056, +0,167], chứa 0, cùng cỡ nhiễu đo được trên dev ~0,04).
- Cấu hình giao (planner tắt): test v3 citation_recall 0,861, refusal 0,839; test v1+v2 (đã xem, không giữ kín, n=120) citation_recall 0,837, refusal 0,991.
- Điểm yếu còn mở: câu thiếu căn cứ (`unanswerable` v3 0,650, n=20). Chi tiết `eval/results/ABLATION.md` ("Phase 3: test"), quyết định `docs/adr/0009-phase3-modular-rag-outcome.md`. Việc người dùng còn lại: duyệt 15 dòng mẫu trong `eval/golden/v3_review.md` (chưa làm), push, mở PR, tắt Kaggle và Docker.
