# Thống kê corpus

Sinh bởi `python -m rag_pipelines.stats`. Token đo trên embed_text bằng tokenizer `AITeamVN/Vietnamese_Embedding`. Ref: chỉ tham chiếu cấp Điều.

| Văn bản | Điều | Khoản | Điểm | Chunk | Chunk phụ lục | Token p50 | Token p95 | Token max | Ref trong corpus | Ref ngoài corpus | Ref explicit_doc=False | Ký tự bị bỏ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BLLD | 220 | 638 | 265 | 706 | 0 | 105 | 231 | 450 | 190 | 2 | 6 | 124 |
| ND145-2020 | 115 | 367 | 398 | 460 | 0 | 143 | 332 | 449 | 343 | 6 | 48 | 50680 |
| ND293-2025 | 5 | 14 | 9 | 57 | 42 | 226 | 441 | 442 | 0 | 1 | 0 | 21753 |
| ND399-2026 | 5 | 12 | 9 | 13 | 0 | 94 | 372 | 372 | 0 | 0 | 0 | 635 |
| LBHXH-2024 | 141 | 543 | 359 | 604 | 0 | 120 | 255 | 392 | 402 | 4 | 26 | 154 |
| ND158-2025 | 45 | 136 | 178 | 186 | 0 | 213 | 389 | 435 | 248 | 25 | 7 | 8252 |
| LVL-2025 | 55 | 200 | 142 | 204 | 0 | 92 | 222 | 409 | 17 | 0 | 0 | 155 |
| ND374-2025 | 46 | 232 | 71 | 266 | 0 | 128 | 395 | 448 | 62 | 16 | 0 | 71195 |
| **Tổng** | 632 | 2142 | 1431 | 2496 | 42 | 120 | 319 | 450 | 1262 | 54 | 87 | 152948 |

## Kích thước trên Supabase (ingest index v1, 2026-12-02)

`pg_total_relation_size('chunks')` = **26,3 MB** (giới hạn < 150 MB); cả database 38,4 MB (gói Free 500 MB). 633 `articles` (gồm 1 Điều phụ lục), 2496 `chunks` đều có embedding, 1250 `legal_refs`.
