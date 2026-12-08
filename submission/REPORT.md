# LAB 21 · Báo cáo

**Lê Anh Quân · 2A202603576 · L3A · bài cá nhân · đường LogiX.** Model Qwen/Qwen3-0.6B; adapter **live**, tự train trong phiên làm bài; mọi phép đánh giá đều chạy thật. Máy: Linux · Tesla T4: compute 7.x < 8.0 → fp16 (bf16 would be emulated). Repo: [K5-L3A-Track3-Day21-LeAnhQuan-2A202603576-LoRASFT](https://github.com/quanle28/K5-L3A-Track3-Day21-LeAnhQuan-2A202603576-LoRASFT). Công cụ AI đã dùng: **OpenAI Codex** (code, vận hành thí nghiệm, phân tích và soạn báo cáo); thành viên cần đọc hiểu kết luận trước khi nộp.

## 1 · Mask audit
Decision 3 của A-0002 mang loss ở 37/1194 token (3.10%): tool-call cuối và EOS. Tool result, system/user và lịch sử là context; inference prefix khớp train. Mode everything tính loss cả context; render nguyên trajectory chỉ khớp lượt cuối. Chi tiết: `submission/mask_audit.md`.

## 2 · Dữ liệu và train
Pool 1058 → 782 PASS → 727 sau khử trùng (cả hai contract); chỉ contract **tool** được train. Dùng **1040 decision row**, 1,118,648 token, 34,400 token mang loss. Tách theo task ID: overlap train/dev = 0; overlap nhóm SQL gold = 0. Không cắt dòng quá dài; chấm lại cả 10 trajectory ngẫu nhiên đều PASS (`data_audit.json`).

LoRA r=16, α=32, dropout=0.05, target=all-linear, lr=0.0002, epoch=1.0, batch=2, effective batch=8, warmup=10, max length=1536, seed=21. 10,092,544 tham số học; **130 bước, 12.44 phút**. Loss đầu/cuối 0.6998/0.0003 phản ánh khớp token train, chưa chứng minh hoàn thành task. Dùng logits chọn vị trí mang loss để vừa VRAM; test xác nhận loss và gradient bằng tính đầy đủ. Cấu hình chính được chốt theo smoke, không chọn theo điểm dev.

## 3 · Base vs adapted (k = 3)
Mỗi contract dùng 20 dev task đầu tiên, cùng ID và temperature=0.7; base thử zero/few (4 example từ train), chọn pass^k cao nhất. SQL dùng cùng prompt few ở hai phía. Trial, token của cả lượt hỏng và nguyên nhân lỗi được lưu trong các JSON.

| Run | Prompt | pass^k | Token / solved |
|---|---|---|---|
| Base tốt nhất | few | 0.35 | 11,072 |
| Adapted | zero | 0.95 | 3,104 |
| Regression SQL: base → adapted | few → few | 0.20 → 0.20 | 1,682 → 1,704 |

**Kết luận:** adapted cao hơn baseline mạnh nhất đã thử trên tool (+60.00 điểm phần trăm); regression SQL thay đổi +0.00 điểm phần trăm. pass^k là tỷ lệ task PASS cả 3 trial, không phải xác suất có ít nhất một lần đúng. Token/solved chia tổng prompt+output của mọi trial cho số trial PASS; không suy ra tiết kiệm nếu mẫu không có PASS. Xem `results/summary.md` và `results/error_analysis.md`.

## 4 · Export và round-trip
Merge W + α/r·BA → GGUF f16 → Q8_0/Q4_K_M bằng llama.cpp b12977, chạy llama-server với Jinja và enable_thinking=false; cùng task ID, k và nhiệt độ như HF.

| File | MB | pass^k |
|---|---|---|
| adapted (HF, trước export) | — | 0.95 |
| n21-f16.gguf | 1198.2 | 1.00 |
| n21-Q8_0.gguf | 639.4 | 1.00 |
| n21-Q4_K_M.gguf | 396.7 | 0.95 |

Template trong GGUF: True; cùng task ID: True. Chênh lệch so HF: n21-f16.gguf: +5.00 điểm %, n21-Q8_0.gguf: +5.00 điểm %, n21-Q4_K_M.gguf: +0.00 điểm %. Sampling/backend và làm tròn khi merge có thể góp phần vào chênh lệch, không quy hết cho quantization.

## 5 · Giới hạn và artifact
Chỉ một seed train và dev slice nhỏ trong một thế giới synthetic; chưa có test set độc lập hay khoảng tin cậy. Chọn prompt tốt nhất trên chính dev tạo thiên lệch lựa chọn; chưa thử many-shot. Checker hữu hạn và kết quả trên một database không chứng minh SQL đúng tổng quát. Không thực hiện bonus sweep hay export bỏ template kwargs. Các smoke bị dừng chỉ là log chẩn đoán, không thay cho run chính.

**[Adapter và GGUF trên Google Drive](https://drive.google.com/drive/folders/1AovOazA2yl7w5R0uLqQkpgbdzrGe1F3Y).** Adapter ở `adapters/n21-lora`; GGUF f16, Q8_0 và Q4_K_M ở `out`. Đây là artifact của run Colab; SHA-256 trong `results/artifact_manifest.json`. Các tệp lớn được gitignore theo đề. Kết quả gốc được nhập từ `Lab21_Colab_Results.zip`, có hash trong `results/colab_import.json`; run Windows được lưu riêng tại `out/windows-run`, không dùng trọng số Windows thay cho artifact Colab. Chưa xác nhận nộp LMS; người học cần đọc hiểu báo cáo trước khi nộp.
