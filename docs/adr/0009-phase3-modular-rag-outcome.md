# ADR 0009: Kết quả Phase 3, planner mặc định tắt, bảy công tắc bị xóa

- Trạng thái: đã chốt. Kế thừa [ADR 0008](0008-modular-rag-bounded-corrective-loop.md). Số liệu: [`eval/results/ABLATION.md`](../../eval/results/ABLATION.md) (mục "Phase 3: ablation tách nguyên nhân", "Task 30 module runs", "nhiễu của đường planner bật", "Phase 3: test").

## Bối cảnh
ADR 0008 để lại câu hỏi: hồi quy của planner (single, từ chối, injection, độ trễ) đến từ planner hay từ `answer_v3`, và có module nào giữ được lợi recall mà không mất từ chối. Phase 3 tách nguyên nhân trên dev v1+v2+v3 (n=116, backend local, nhiệt độ 0), thử bốn module (`keeporig`, `pv2`, `gate`, `cite`) theo quy tắc giữ đặt trước khi thấy số (đích tăng, cận dưới CI95 >= -0,02, không chỉ số bảo vệ giảm quá 0,03), rồi chạy một lần trên test v3 giữ kín (n=68).

## Quyết định
- `PLANNER_ENABLED` mặc định `False`. Không module Phase 3 nào qua quy tắc giữ, nên cấu hình giao trùng với planner tắt (đường condense + một truy vấn), prompt `answer_v3`, `CORRECT_MAX_ROUNDS=0`.
- Xóa cùng mã và test của chúng bảy công tắc: `PLANNER_GATE`, `PLANNER_N1_FALLBACK`, `PLANNER_KEEP_ORIGINAL`, `CITE_INFER`, `SUFFICIENCY_MARGIN`, `ANSWER_PROMPT`, `PLANNER_PROMPT` (cùng prompt `planner_v2`). Giữ `PLANNER_ENABLED` và `CORRECT_MAX_ROUNDS`, hai công tắc còn có giá trị so sánh.
- Mở rộng theo tham chiếu (Task 29) và prompt `answer_v4` (Task 28) không làm. Kiểm tra đủ căn cứ (Task 27) không chạy vì chỉ kích hoạt ở n < 2, đường chỉ chiếm 2/113 câu.

## Vì sao
- Planner bật tăng recall (dev +0,125 [+0,026, +0,217]) nhưng `unanswerable` refusal giảm 0,286 (CI95 loại 0, nhiễu planner-bật đo được 0,107) và độ trễ gấp khoảng 2 lần. refusal_accuracy là chỉ số bảo vệ, nên planner bật không qua quy tắc giữ.
- Bốn module sửa từng mặt đều trượt ít nhất một vế: `keeporig` (recall không tăng, refusal -0,047), `pv2` (single recall -0,176, vượt nhiễu của nhóm này), `gate` (cận dưới refusal -0,028), `cite` (đích single recall không tăng, refusal -0,057 trong vùng nhiễu).
- Nhiễu của đường planner bật là thật (chạy lặp `R`: refusal -0,038, `unanswerable` -0,107), khác đường tắt (nhiễu 0). Vì vậy hai kết luận "không thấy lợi" của `keeporig`, `cite` không phải bằng chứng có hại.
- Test v3 giữ kín (một lần mỗi cấu hình, planner tắt A, bật B): theo §5.4, 3 hàng đạt (single recall 0,900 → 0,967, numeric 0,714 → 0,714, TTFT p95 17,8 s), 3 không đạt (refusal 0,839 → 0,786, `unanswerable` 0,650 → 0,450; injection 0,917 → 0,750, 2 câu; TTFT p50 single +7,3 s), 1 không đo được (multi_hop + compare, v3 không có loại này). Recall tăng +0,056 [-0,056, +0,167], CI95 chứa 0, cùng cỡ nhiễu đo được trên dev (~0,04). n=68, nên đây là hướng, không phải bằng chứng chắc.

## Hệ quả
- Production và mặc định trong mã cùng chạy đường tuyến tính. Pipeline planner vẫn có (`PLANNER_ENABLED=1`) cho ai muốn đổi từ chối lấy recall, kèm cảnh báo độ trễ gấp đôi. Biến `PLANNER_ENABLED=0` trên Vercel do chủ repo đặt, không kiểm chứng được từ repo.
- Hồi quy từ chối không biến mất khi tắt planner: cấu hình giao trả lời 7/20 câu `unanswerable` của golden v3 (refusal 0,650). Hướng sửa chưa thử: ngưỡng tin cậy khác với điểm rerank (điểm câu thiếu căn cứ chồng lấn với câu có đáp án), đánh dấu rõ ở ABLATION.md.
- Số trên test v1+v2 (cấu hình giao, n=120: citation_recall 0,837, refusal 0,991) ghi nhãn "đã xem, không giữ kín". Split test v3 đã dùng hết một lần, không chạy lại.
- Muốn kết luận chắc hơn về planner cần golden lớn hơn (nhất là `multi_hop`/`compare` trong bộ giữ kín) và chạy lặp để đo nhiễu từng nhóm.
