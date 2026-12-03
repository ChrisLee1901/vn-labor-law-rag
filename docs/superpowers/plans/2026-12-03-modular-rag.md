# Modular RAG (hướng A): Plan tổng

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development. Implementer và reviewer subagent chạy model **sonnet**. Steps use checkbox (`- [ ]`) syntax for tracking.

**Spec:** `docs/superpowers/specs/2026-12-03-modular-rag-design.md`

Plan được chia theo phase. Phải làm **đúng thứ tự**, phase sau dùng kết quả đo và các interface của phase trước.

| Phase | File | Nội dung | Cổng sang phase sau |
|---|---|---|---|
| 0 | `2026-12-03-modular-rag-phase0.md` | Nền đo lường: temp 0, mốc ngày tương đối, eval nâng cấp, golden v2, FTS weight, spike JSON, baseline | `ABLATION.md` có baseline temp 0 + `context_recall`; `docs/spikes.md` có cách ép JSON; `FTS_WEIGHT` đã chốt |
| 1 | `2026-12-03-modular-rag-phase1.md` | Pipeline: `chat_json`, planner, truy hồi nhiều truy vấn, `ref_neighbors`, grader, correct, answer v3, điều phối, `data-steps`, UI | Backend + frontend xanh toàn bộ, offline không đổi |
| 2 | `2026-12-03-modular-rag-phase2.md` | Ablation, chốt mặc định, tài liệu, PR | Tiêu chí nhận ở spec §5.4 đã được kiểm (đạt hoặc ghi rõ không đạt) |

Quy tắc chung cho mọi phase nằm ở mục "Global Constraints" của từng file (giống nhau).
