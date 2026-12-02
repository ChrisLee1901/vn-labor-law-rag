-- Tắt chặn từ chối bằng điểm rerank (tau = 0, điểm rerank >= 0 nên không bao giờ chặn); LLM tự từ chối theo prompt answer_v2.
-- Lý do: Vietnamese_Reranker cho điểm sát 0 với nhiều câu trả lời được nên mọi tau > 0 từ chối nhầm.
-- Split dev (n=40, bỏ nhãn test): tau=0.001 + v1: precision 0.625, recall 0.672, refusal_accuracy 0.842;
-- tau=0 + v2 + guard injection: precision 0.698, recall 0.797, refusal_accuracy 0.974.
update app_config set value = '0', updated_at = now() where key = 'refusal_tau';
