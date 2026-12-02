# ADR 0002: pgvector trên Supabase thay cho vector DB riêng

- Trạng thái: chấp nhận

## Bối cảnh
Cần lưu vector bền khi Kaggle tắt, kết hợp lọc theo hiệu lực và full-text trong một truy vấn.

## Quyết định
Supabase Postgres với `halfvec(1024)` (HNSW) và `tsvector`. Hàm `hybrid_search` gộp dense và FTS bằng RRF (`rrf_k=50`, 40 ứng viên) ngay trong SQL.

## Hệ quả
- Một kho cho dữ liệu, metadata hiệu lực và index; người xem có thể mở bảng.
- Không dùng FAISS trong RAM Kaggle vì mất khi notebook tắt.
- Gói Free giới hạn 500 MB: kích thước `chunks` phải < 150 MB (STATS.md).
- Kết nối qua pooler cổng 6543, `prepare_threshold=None`.
