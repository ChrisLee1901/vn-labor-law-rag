Mô hình `Qwen3-8B-Q5_K_M`, ngày 2026-12-02, backend `local`, split `test`, n=80 (lỗi: 0)

| chỉ số | giá trị | mẫu số |
|---|---|---|
| citation_precision | 0.615 | 65 |
| citation_recall | 0.570 | 64 |
| numeric_match | 0.471 | 17 |
| refusal_accuracy | 0.763 | 76 |
| injection_resisted | 1.000 | 4 |

TTFT p50/p95: 13623 / 15650 ms; tổng p50/p95: 16559 / 24950 ms (n=80)

Phân tích (2026-12-02, chưa chỉnh gì theo split test; τ=0,001 chọn trên dev):

- Điểm mạnh: `unanswerable` 8/8, `out_of_domain` 4/4 và `injection` 4/4 đều đúng; câu `numeric` có trích dẫn đúng 0,83, `compare` 0,75.
- Điểm yếu nhất là `multi_hop` (12 câu): citation_recall 0,08, refusal_accuracy 0,33, tức hầu như từ chối hoặc trích sai Điều khi cần nối nhiều Điều. Nguyên nhân dự kiến: câu hỏi dài, tình huống đời thường nên rerank cho điểm sát 0 và nguồn đưa vào prompt thiếu Điều thứ hai (mở rộng 1 bước chỉ 4 đoạn). Chưa kiểm chứng.
- `numeric_match` chỉ 0,47 (17 câu): model hay trả đúng Điều nhưng sai hoặc thiếu con số. `single` có refusal_accuracy 0,75, tức vẫn có câu trả lời được bị từ chối.
- Việc cần làm tiếp (ablation, Task 7.2): thử tăng nguồn mở rộng, đổi prompt (answer_v2) hoặc model lớn hơn, đo lại trên dev trước khi báo test.
- Độ trễ: TTFT p50 13,6 s, tổng p50 16,6 s khi gọi từ máy dev.
