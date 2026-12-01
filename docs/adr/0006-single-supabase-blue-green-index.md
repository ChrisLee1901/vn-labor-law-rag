# ADR 0006: Một project Supabase, đổi index kiểu blue/green

- Trạng thái: chấp nhận

## Bối cảnh
Gói Free chỉ có 2 project; một project đã dành cho dự án khác.

## Quyết định
Một project duy nhất. Migration chỉ additive. Muốn đổi chunking/embedder thì ingest `--index-version N` mới rồi đổi `app_config.active_index_version`; không xóa hay ghi đè index đang active. Test và CI dùng Postgres pgvector tạm.

## Hệ quả
- Rollback bằng một UPDATE. Tốn thêm dung lượng khi hai index cùng tồn tại.
- Dev local không được ghi vào index active.
