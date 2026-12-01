-- τ từ chối: 0.35 -> 0.001. Chỉnh trên split dev (40 câu, bỏ injection): điểm rerank của Vietnamese_Reranker
-- sát 0 cho nhiều câu trả lời được (trung vị ~0.1) nên 0.35 từ chối 21/32 câu đó; câu ngoài phạm vi <= 0.002.
-- Dev: 0.35 đúng 17/38, 0.001 đúng khoảng 34/38. Đổi tiếp thì tạo migration mới kèm số liệu eval.
update app_config set value = '0.001', updated_at = now() where key = 'refusal_tau';
