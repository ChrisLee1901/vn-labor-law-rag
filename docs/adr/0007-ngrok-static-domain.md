# ADR 0007: ngrok domain tĩnh làm tunnel tới Kaggle

- Trạng thái: chấp nhận

## Bối cảnh
Notebook Kaggle không có IP công khai; Vercel cần một URL cố định để đặt trong env.

## Quyết định
ngrok free với 1 domain tĩnh, ghim `pyngrok==7.2.3` (bản 9.x dùng `/api/endpoints` và từ chối `domain=`). Backend chỉ chấp nhận `LLM_BASE_URL` khớp regex ngrok (chống SSRF); gateway luôn đòi bearer trừ `/health`.

## Hệ quả
- Đã đo: SSE 150/150 sự kiện qua ngrok, không bị cắt hay gộp (`docs/spikes.md#sse`).
- Giới hạn 20k request/tháng. Domain và token không nằm trong repo.
