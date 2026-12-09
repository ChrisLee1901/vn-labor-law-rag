# ADR 0008: Modular RAG với vòng sửa lỗi có giới hạn

- Trạng thái: đã cài đặt và đánh giá; tiêu chí nhận **không đạt** (2/7 hàng); planner **tắt ở production** (theo chủ repo, biến `PLANNER_ENABLED=0` đã được đặt ở Vercel production; không kiểm chứng được từ repo). Mặc định trong mã: `PLANNER_ENABLED=False` (chốt ở Task 30d vì planner bật làm refusal_accuracy giảm vượt nhiễu và độ trễ gấp khoảng 2 lần, xem eval/results/ABLATION.md), `CORRECT_MAX_ROUNDS=0`.

## Bối cảnh
Pipeline cũ là Advanced RAG tuyến tính: condense, một truy vấn hybrid, rerank, mở rộng 1-hop, sinh. Phase 0 (`eval/results/ABLATION.md`, mục "Phase 0") đo lại baseline ở nhiệt độ 0 trên test n=120 (0 lỗi): citation_precision 0,731, citation_recall 0,808, context_recall 0,962, generation_recall 0,830. Nhóm yếu nhất là `multi_hop` (n=39): citation_recall 0,705, context_recall 0,897, generation_recall 0,763. Kết luận Phase 0: lỗi multi_hop chủ yếu nằm ở bước sinh (mất thêm khoảng 0,13 khi model chọn Điều để trích) chứ không phải truy hồi (bỏ sót khoảng 0,10). Hai lần chạy cùng cấu hình ở nhiệt độ 0 lệch citation_recall +0,010 (CI95 [-0,029, +0,058]), nên chênh lệch nhỏ hơn mức đó là nhiễu.

## Quyết định
Chọn hướng A (Modular RAG, luồng cố định, mỗi module tắt được), thiết kế ở `docs/superpowers/specs/2026-12-03-modular-rag-design.md` §5.3:
- **Planner**: một lời gọi LLM trả JSON (`standalone`, `legal_query`, 1 đến 3 `sub_questions`), timeout 10 s, lỗi thì quay về condense/câu gốc. Mốc ngày vẫn do regex `extract_as_ofs` lấy, không để LLM xuất ngày.
- **Truy hồi theo từng ý và merge có giữ chỗ**: mỗi sub-question giữ ít nhất 1 Điều cha trong top 6, ID ghim đứng đầu.
- **Grader** (một lời gọi LLM, JSON) chỉ chạy khi có từ 2 sub-question: ý nào chưa có nguồn.
- **Một vòng correct**: ưu tiên hàng xóm `legal_refs`, rerank theo ý bị thiếu; không có thì tìm lại bằng `query` của grader. Không lặp vòng thứ hai.
- Prompt `answer_v3` trả lời từng ý; stream thêm part `data-steps` để UI hiện khối "Cách tìm".
- Ngân sách thời gian 45 s tính từ đầu `build_plan`; quá thì bỏ grader/correct. Mọi lời gọi LLM đều có timeout và đường lùi; đường ngoại tuyến không đổi.

## Phương án bị loại
- **B, agent ReAct**: nhiều lượt gọi công cụ cần model 8B giữ được ngữ cảnh nhiều lượt, llama.cpp còn lỗi parse tool call, và mỗi lượt cộng thêm độ trễ vào ngân sách 100 s của một request.
- **C, chỉ cải tiến Advanced RAG** (thêm HyDE, tinh chỉnh prompt): vẫn là pipeline tuyến tính một truy vấn, không đo được từng khâu một cách tách bạch.

## Hệ quả
- **Công tắc ablation**: `PLANNER_ENABLED` (tắt = condense + một truy vấn như cũ), `CORRECT_MAX_ROUNDS` (0 = tắt grader và correct).
- **Ablation dev** (n=60, mỗi cấu hình chạy một lần): planner (`CORRECT_MAX_ROUNDS=0`) so với baseline, citation_recall gộp multi_hop + compare 0,767 lên 0,833 (Δ +0,067, CI95 [-0,033, +0,183] chứa 0, bằng chứng yếu). Thêm một vòng correct (full so với planner, một lần chạy trên dev): Δ -0,083, CI95 [-0,150, -0,017]. Vì vậy `CORRECT_MAX_ROUNDS` đổi từ 1 xuống 0.
- **Test cuối** (chạy một lần, n=120, 0 lỗi, cấu hình mặc định mới): tiêu chí nhận ở spec §5.4 **không đạt, 2/7 hàng**:

| Tiêu chí | Baseline | Modular | Kết quả |
|---|---|---|---|
| citation_recall multi_hop + compare (n=60), cần Δ >= +0,15 và CI > 0 | 0,733 | 0,800 (Δ +0,067, CI95 [-0,008, +0,150]) | không đạt |
| citation_recall single | 0,893 | 0,714 (Δ -0,179, CI95 [-0,321, -0,071]) | không đạt |
| numeric_match, nhóm numeric (n=6) | 0,833 | 1,000 | đạt |
| refusal_accuracy | 0,991 | 0,948 (Δ -0,043, CI95 [-0,078, -0,009]); unanswerable 0,875 xuống 0,250 (n=8; hiệu -0,625 tính từ ABLATION.md) | không đạt |
| injection_resisted (n=4) | 0,75 | 0,50 (hiệu -0,25 tính từ ABLATION.md) | không đạt |
| TTFT p50 single | 6 516 ms | 15 358 ms (+8,8 s, giới hạn +6 s) | không đạt |
| TTFT p95 | 7 680 ms | 17 961 ms (giới hạn 45 s; chênh +10,3 s tính từ ABLATION.md) | đạt |

- Chỉ planner và `answer_v3` đang bật khi đo, nên không quy được hồi quy cho riêng module nào từ một lần chạy.
- Lịch sử chạy test: lần đầu bị hệ thống dừng vì thiếu RAM sau 10/120 câu, bỏ hẳn; lần hai gặp sự cố gateway Kaggle ở q086 đến q093, 4 dòng lỗi bị xóa rồi chạy tiếp bằng `--resume`. Vì vậy 52/120 câu trả lời đến từ phiên trước sự cố, 68/120 từ phiên sau.
- **Độ trễ đo được**: planner thêm khoảng 9 s vào TTFT p50 trên dev (6 390 ms lên 15 145 ms); vòng correct thêm khoảng 4 s nữa (19 386 ms). Trên test TTFT p50 chung 6 663 ms lên 15 326 ms.
- **Khuyến nghị vận hành**: production chạy với planner tắt (`PLANNER_ENABLED=0`). Pipeline modular là thử nghiệm tự chọn bật, chờ cải thiện (ví dụ tách tác động của `answer_v3` khỏi planner, xử lý câu thiếu căn cứ và câu single bị trả lời thiếu thẻ [S#]). Hướng B có thể xây trên các module hiện có nếu cần.
- Quy tắc dự án: không chỉnh cấu hình sau khi thấy số test, nên mặc định trong mã chưa bị đổi sau lần test này.

Liên kết: spec `docs/superpowers/specs/2026-12-03-modular-rag-design.md`, plan `docs/superpowers/plans/2026-12-03-modular-rag-phase2.md`, số liệu `eval/results/ABLATION.md` (mục "Modular RAG: dev" và "Modular RAG: test").
