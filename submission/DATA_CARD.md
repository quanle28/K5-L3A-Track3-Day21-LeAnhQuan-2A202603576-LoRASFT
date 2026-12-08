# Data card · LogiX (bổ sung cho đường mặc định)

- Nguồn: `data/tasks.jsonl` và `data/trajectories.jsonl` do bộ lab cung cấp từ [repo gốc](https://github.com/VinUni-AI20k/K5-L34-Track3-Day21-LoRA-SFT-Lab-Student). LogiX-VN là công ty hư cấu; dữ liệu synthetic, không phải dữ liệu khách hàng thực.
- Quyền sử dụng: dữ liệu được cung cấp cho bài lab; repo không kèm giấy phép dữ liệu riêng nên không tự gán giấy phép mở để tái phân phối bên ngoài. Model Qwen3-0.6B có giấy phép Apache-2.0; bản tải lưu tại `out/base-model/LICENSE`.
- Làm sạch: lọc `verdict.ok`, khử trùng bằng task ID và messages đã chuẩn hóa key; mỗi assistant decision thành một row, chỉ giám sát quyết định cuối và EOS; không cắt âm thầm dòng quá dài.
- Held-out: dùng split task ID có sẵn; SQL được tách theo nhóm `gold_sql`. Thống kê, hash SHA-256 tệp nguồn, độ dài token và kiểm tra overlap nằm trong `results/data_audit.json`.
- Benchmark: tool-call JSON được thực thi trên bản sao SQLite riêng cho mỗi trial, checker xem state cuối, grounding và tính nhất quán với câu trả lời; SQL chạy câu SELECT và so tập kết quả. Base và adapted dùng cùng task ID, k và nhiệt độ; regression SQL không được đưa vào train.
- Điểm mù: chỉ một thế giới synthetic cố định; checker dùng quy tắc/ngôn ngữ hữu hạn, không thay thế đánh giá chất lượng hội thoại hoặc hệ thống production. So tập kết quả SQL không chứng minh truy vấn đúng cho mọi database. Chấm lại trajectory bằng chính checker là kiểm tra nhất quán, không phải xác minh độc lập mọi yêu cầu nghiệp vụ.
- Đây là đường LogiX nên không có `free_check.json`; không sử dụng benchmark riêng của đường tự do.
