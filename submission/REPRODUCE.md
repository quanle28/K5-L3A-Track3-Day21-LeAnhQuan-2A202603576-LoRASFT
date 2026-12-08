# Chạy lại bài trên Windows

**Bài nộp chính là run Colab T4**, được nhập từ `Lab21_Colab_Results.zip`; xem `results/colab_import.json`. Để tái lập run đó, mở `notebooks/Lab21_Colab_Complete.ipynb`, dùng bundle do `python tools/prepare_colab.py` tạo và chạy từ đầu trên T4. Phần bên dưới là hướng dẫn cho run Windows độc lập, không thay thế artifact Colab.

Yêu cầu: Python 3.12, các gói trong `requirements.txt`, GPU 4 GB hoặc lớn hơn và đủ dung lượng cho model/merged/GGUF. Cấu hình đã đo trên GTX 1650 dùng FP32 thuần, batch 1, effective batch 8; không áp dụng tốc độ của Colab T4 cho máy này.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-0.6B', revision='c1899de289a04d12100db370d81485cdf75e47ca', local_dir='out/base-model')"
$env:PYTHONIOENCODING = 'utf-8'
$env:USE_HUB_KERNELS = 'NO'
.venv/Scripts/python.exe -m pytest -q tests
.venv/Scripts/python.exe tools/audit_data.py out/base-model
.venv/Scripts/python.exe steps/1_mask_audit.py --model out/base-model --mode everything
Copy-Item results/mask_audit.json results/mask_everything.json
.venv/Scripts/python.exe steps/1_mask_audit.py --model out/base-model
.venv/Scripts/python.exe steps/2_train.py --model out/base-model --smoke --batch 1 --precision fp32 --selective-loss
powershell -ExecutionPolicy Bypass -File tools/run_lab.ps1 -Batch 1 -Limit 20
```

Lệnh cuối train thật rồi chạy compare, export, tính lại metric từ trial, sinh REPORT và chạy verify; mỗi bước dừng nếu exit code khác không. Chạy `-SkipTrain` để giữ adapter đã có và chạy lại các bước sau; các file kết quả cùng tên sẽ bị ghi đè. Sao lưu kết quả cũ trước khi chạy lại. `record_plan.py` lưu kế hoạch trước đánh giá và cố ý không ghi đè kế hoạch đang có.

Bước export tìm công cụ trong PATH hoặc `.llama-bin`; nếu thiếu, tải bản Windows CPU b12977 chính thức. Converter và gguf-py cùng tag được sparse-clone vào `.llama.cpp`. Cần mạng cho lần tải đầu: model, converter và binary; không cần API trả phí. `run_lab.ps1` dùng model đã tải nên bật HF offline và tắt Hub kernels; tải converter/binary qua GitHub vẫn hoạt động.

`--selective-loss` giảm phép chiếu vocab tại vị trí bị ignore, không cắt context hoặc thay mask. Test `test_selective_loss.py` so loss và gradient với causal loss đầy đủ. `--precision fp32` tránh AMP chậm trên cấu hình đã đo; các máy khác có thể dùng mặc định của lab nhưng phải ghi lại cấu hình thực tế.

Các log smoke bị dừng là bằng chứng chẩn đoán, không phải adapter chính. Chỉ `adapters/n21-lora/train_meta.json` và bản sao `results/train_meta.json` mô tả run chính. Các JSON base/adapted có từng trial để tính lại pass^k và token/solved.

Trước khi nộp: đọc hiểu REPORT và mask audit, xác nhận thông tin TEAM, đưa adapter/GGUF lên HF hoặc Drive và điền link trong REPORT, commit/push phần code và results, rồi tự nộp link repo lên LMS. Không commit model/GGUF hay khóa truy cập.
