# Kiểm tra đủ căn cứ ở vùng biên rerank (Task 27)

1. Tiền lệ trong tài liệu nghiên cứu: không có.
2. Controlling Risk of RAG không dùng ngưỡng điểm truy hồi và không có quy trình hiệu chỉnh.
3. LIT-RAGBench không đưa ngưỡng hay prompt; chỉ ghi nhận mô hình nhỏ hay từ chối nhầm ở nhóm multi_hop có thực thể ẩn.
4. Đây là thực nghiệm của dự án: hỏi grader khi `tau <= max rerank < tau + margin`. Đã xóa ở Task 30d, không đo vì chỉ áp dụng đường n<2.
5. Chỉ hiệu chỉnh `margin` trên dev, đo cả hai chiều: bắt thêm câu `unanswerable`, và từ chối nhầm câu có đáp án (riêng nhóm multi_hop). (đã xóa ở Task 30d)
6. Chỉ áp dụng khi planner trả 1 ý (hoặc không có planner): grader một truy vấn. Đường n >= 2 bỏ qua vì đã có grader nhiều ý và dễ từ chối nhầm; sweep hoặc task sau quyết định có mở rộng không. (đã xóa ở Task 30d)
