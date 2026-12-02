# ADR 0005: Golden set do Claude soạn, kiểm chéo độc lập

- Trạng thái: chấp nhận

## Bối cảnh
Cần 120 câu có nhãn cấp Điều/Khoản, không có thời gian gán tay.

## Quyết định
Subagent Claude sinh câu từ văn bản gốc, một lượt Claude độc lập kiểm lại từng đáp án và nhãn, câu không khớp bị bỏ, người đọc thử 20 câu ngẫu nhiên (seed 42). Chia dev 40 / test 80; chỉ báo số liệu trên test.

## Hệ quả
- Claude khác họ với Qwen nên giảm thiên vị; chỉ dùng cho eval, không nằm trong đường trả lời (không phạm luật cứng 1).
- README ghi trung thực "Claude sinh + tự kiểm chéo + N câu người kiểm". Độ đúng thật phụ thuộc kết quả đọc 20 câu.
