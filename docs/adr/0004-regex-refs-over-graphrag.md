# ADR 0004: Tham chiếu chéo bằng regex thay cho GraphRAG

- Trạng thái: chấp nhận

## Bối cảnh
Văn bản luật hay viết "theo Điều X" hoặc "Nghị định Y". Cần kéo Điều được dẫn vào ngữ cảnh.

## Quyết định
Trích `legal_refs` bằng regex lúc ingest, lưu thành bảng. Lúc truy vấn mở rộng 1 bước, tối đa 4 đoạn, chỉ theo văn bản có hiệu lực tại `as_of`.

## Hệ quả
- Rẻ, xác định, kiểm thử được; không cần LLM lúc ingest.
- Bỏ sót tham chiếu diễn đạt bất thường và không đi quá 1 bước. Đo lợi ích bằng `citation_recall` (ablation, Task 7.2).
