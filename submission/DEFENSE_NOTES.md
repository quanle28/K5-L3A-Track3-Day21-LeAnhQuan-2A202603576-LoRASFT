# Ghi chú đọc hiểu trước khi nộp

Đây là tài liệu Codex hỗ trợ soạn để người học kiểm tra lại hiểu biết theo RULES.md; không phải xác nhận người học đã tự giải thích được bài.

- **Mục tiêu thí nghiệm:** so adapter với chính model nền có prompt tốt nhất trong các prompt đã thử. So với zero-shot đơn lẻ có thể làm lợi cho fine-tune nếu few-shot đã giải quyết được bài toán.
- **Mask và row:** mỗi row kết thúc ở một quyết định assistant; loss chỉ trên phần cần sinh và EOS. Các tool result vẫn nằm trong input để model có thông tin, nhưng nhãn là `-100` để không bắt model học tự sinh observation.
- **Qwen3 chat template:** vị trí assistant cuối có khối think rỗng khi tắt thinking. Render toàn trajectory khiến các lượt giữa không có cùng prefix như khi sinh thật. Cần tách theo decision và kiểm tra prefix, không chỉ mask theo role.
- **Held-out:** tách theo task ID trước khi tạo row. Nếu chia ngẫu nhiên theo row, lịch sử và câu trả lời của cùng task có thể lọt sang hai phía. SQL còn cần tách nhóm đáp án để tránh cùng truy vấn gold xuất hiện cả train và dev.
- **LoRA:** đóng băng W và học hai ma trận hạng thấp A, B; trọng số hiệu dụng là W + (α/r)BA. `r` điều khiển hạng và số tham số, `α` là hệ số scale. Ít tham số học không đồng nghĩa không cần bộ nhớ cho activation và phép backward qua model nền.
- **Loss và task:** cross-entropy đo khả năng dự đoán token trên dữ liệu train. Tool-call đúng cú pháp vẫn có thể sai xe, sai hub, sai điều kiện vận hành hoặc báo hoàn thành khi database chưa đổi. Vì thế cần thực thi tool rồi chấm state cuối.
- **pass^k:** với mỗi task, lấy AND của k verdict; lấy trung bình các giá trị đó trên tập task. Đây là độ ổn định qua tất cả lượt, khác pass@k vốn quan tâm có ít nhất một lượt thành công. `pass1` trong repo là trung bình thành công trên mọi trial.
- **Token/solved:** cộng prompt token và completion token của cả trial thành công lẫn thất bại, chia cho số trial PASS. Khi không có trial PASS, kết quả không xác định (`null`), không được gán bằng không.
- **Regression:** train chỉ contract tool; đo SQL với cùng prompt few-shot trước và sau khi gắn adapter. Chênh lệch cho thấy tác động sang năng lực không được train; một dev slice nhỏ chưa đủ chứng minh model giữ nguyên mọi năng lực.
- **Tối ưu VRAM trong bài:** causal loss chỉ dùng logits ngay trước token mang nhãn. Bỏ phép chiếu vocab ở các vị trí bị ignore giữ nguyên cross-entropy và gradient; test so cả hai trên Qwen3 nhỏ, có padding và mask khác nhau giữa các dòng. Run Windows thử FP32 thuần trên GTX 1650; bài nộp chính dùng Colab T4 với AMP FP16, như `results/train_meta.json` ghi nhận.
- **GGUF:** merge adapter trước, chuyển sang GGUF rồi lượng tử hóa. GGUF giữ template riêng; lỗi template, làm tròn trọng số, quantization và backend sampling đều có thể làm điểm khác HF. Vì thế phải chạy lại cùng slice và k, không suy chất lượng từ dung lượng file.
- **Giới hạn:** đọc số và lỗi trực tiếp từ REPORT, summary và các trial JSON; chỉ kết luận cho slice đã đo. Chưa có test độc lập; không chọn lại task, checkpoint hoặc prompt theo hướng làm đẹp điểm.
