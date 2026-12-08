"""Build a self-contained Colab notebook and a small source-only upload bundle."""
import ast
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cells = []


def markdown(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)})


def code(text):
    ast.parse(text)
    cells.append({"cell_type": "code", "metadata": {}, "source": text.splitlines(keepends=True),
                  "execution_count": None, "outputs": []})


markdown("""# LAB 21 · Lê Anh Quân · Colab hoàn chỉnh
Chọn **Runtime → Change runtime type → T4 GPU**, rồi chạy từ trên xuống.
Notebook dùng mã nguồn đã sửa và dữ liệu trong `Lab21_Colab_Source.zip`, không phụ thuộc việc đã push GitHub.
Giữ đủ 1.040 row train, một epoch; chốt 20 dev task mỗi contract, k=3 trước khi xem điểm.
Các cell dùng `check=True`: lỗi sẽ dừng, không tạo kết quả giả. Không có số đo Colab nào được điền sẵn.
""")
code('''from pathlib import Path
from google.colab import files
import os, subprocess, sys, zipfile

uploaded = files.upload()  # Chọn Lab21_Colab_Source.zip
archive = next(name for name in uploaded if name.endswith('.zip'))
workspace = Path('/content/lab21')
workspace.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as bundle:
    for member in bundle.infolist():
        target = (workspace / member.filename).resolve()
        if not target.is_relative_to(workspace.resolve()):
            raise ValueError('Unsafe ZIP member')
    bundle.extractall(workspace)
os.chdir(workspace)
print('Workspace:', Path.cwd())
''')
code('''os.environ['USE_HUB_KERNELS'] = 'NO'
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['N21_GPU_LAYERS'] = '99'
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-r', 'requirements.txt'], check=True)
import torch
assert torch.cuda.is_available(), 'Chọn Runtime → Change runtime type → T4 GPU, rồi chạy lại.'
print(torch.cuda.get_device_name(), 'VRAM GB:', torch.cuda.get_device_properties(0).total_memory / 1e9)
from huggingface_hub import snapshot_download
MODEL = snapshot_download('Qwen/Qwen3-0.6B', revision='c1899de289a04d12100db370d81485cdf75e47ca', local_dir='out/base-model')
os.environ['HF_HUB_OFFLINE'] = '1'
def run(*args):
    print('$', ' '.join(str(x) for x in args), flush=True)
    subprocess.run([sys.executable, '-u', *map(str, args)], check=True)
run('-m', 'pytest', '-q', 'tests')
''')
markdown('''## Lưu bền trước khi chạy lâu
Cell sau kết nối Drive để sao lưu adapter ngay sau train, cùng kết quả và GGUF sau export.
Google sẽ yêu cầu bạn cấp quyền gắn Drive; nếu không muốn dùng Drive, đặt `USE_DRIVE = False` và dùng cell tải ZIP ở cuối.
''')
code('''USE_DRIVE = True
BACKUP = None
if USE_DRIVE:
    from google.colab import drive
    drive.mount('/content/drive')
    BACKUP = Path('/content/drive/MyDrive/Lab21-LeAnhQuan')
    BACKUP.mkdir(parents=True, exist_ok=True)
print('Backup:', BACKUP)

import shutil
def backup(relative):
    if BACKUP is not None:
        source = Path(relative)
        destination = BACKUP / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(source, destination)
''')
markdown('''## CP1 · Mask và held-out
Kế hoạch đánh giá được lưu trước khi chạy dev. Nhận xét mask đã có trong bundle, cần đọc hiểu trước khi nộp.
''')
code('''run('tools/audit_data.py', MODEL)
run('steps/1_mask_audit.py', '--model', MODEL, '--mode', 'everything')
shutil.copy2('results/mask_audit.json', 'results/mask_everything.json')
run('steps/1_mask_audit.py', '--model', MODEL)
if not Path('results/run_plan.json').exists():
    run('tools/record_plan.py')
    import json
    plan_path = Path('results/run_plan.json')
    plan = json.loads(plan_path.read_text())
    plan['training'] = 'all 1040 tool decision rows, one epoch, r=16 alpha=32 all-linear lr=2e-4, effective batch 8; automatic CUDA precision'
    plan['runtime_gpu'] = torch.cuda.get_device_name()
    plan_path.write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding='utf-8')
backup('results')
''')
markdown('''## CP2 · Smoke rồi train đủ
Trên T4 dùng AMP FP16 tự động, batch 2, effective batch 8. Không dùng cấu hình FP32 dành riêng cho GTX 1650.
Nếu OOM, đổi `BATCH = 1`, chạy lại cell này; không thay dữ liệu hay slice theo điểm dev.
''')
code('''BATCH = 2
run('steps/2_train.py', '--model', MODEL, '--smoke', '--batch', BATCH, '--selective-loss')
run('steps/2_train.py', '--model', MODEL, '--batch', BATCH, '--selective-loss')
shutil.copy2('adapters/n21-lora/train_meta.json', 'results/train_meta.json')
backup('adapters/n21-lora')
backup('results')
print('Adapter đã được sao lưu nếu bật Drive.')
''')
markdown('''## CP3 · Base zero/few, adapted zero và regression SQL
Cùng 20 dev task đầu mỗi contract, cùng k=3, temperature=0.7. Nhãn live: adapter được train trong notebook này.
''')
code('''run('steps/3_compare.py', '--model', MODEL, '--adapter', 'adapters/n21-lora', '--limit', 20, '--k', 3, '--batch', 4)
backup('results')
print(Path('results/summary.md').read_text(encoding='utf-8'))
''')
markdown('''## CP4 · Merge → f16/Q8_0/Q4_K_M → chạy lại dev
Tự tải llama.cpp b12977. Dùng GPU layers cho llama-server để tận dụng T4. Cần giữ phiên Colab kết nối trong lúc chạy.
''')
code('''run('steps/4_export.py', '--model', MODEL, '--adapter', 'adapters/n21-lora', '--limit', 20, '--k', 3)
run('tools/check_results.py')
run('tools/finalize_submission.py')
run('verify.py')
backup('results')
backup('submission')
for gguf in Path('out').glob('n21-*.gguf'):
    backup(gguf)
print(Path('submission/REPORT.md').read_text(encoding='utf-8'))
''')
markdown('''## Lấy kết quả về để hoàn thiện repo
ZIP nhỏ dưới đây chứa kết quả/báo cáo, không chứa trọng số. Adapter và GGUF ở thư mục Drive đã sao lưu; bạn cần bật chia sẻ, lấy link và điền vào REPORT trước khi nộp LMS.
Nếu không dùng Drive, cell tùy chọn cuối tải một ZIP lớn có cả adapter và GGUF.
''')
code('''result_zip = Path('/content/Lab21_Colab_Results.zip')
with zipfile.ZipFile(result_zip, 'w', zipfile.ZIP_DEFLATED) as bundle:
    for folder in ('results', 'submission'):
        for item in Path(folder).rglob('*'):
            if item.is_file():
                bundle.write(item, item.as_posix())
    bundle.write('TEAM.md', 'TEAM.md')
files.download(str(result_zip))
print('Nếu bật Drive:', BACKUP)
''')
code('''DOWNLOAD_LARGE_ARTIFACTS = False
if DOWNLOAD_LARGE_ARTIFACTS:
    artifact_zip = Path('/content/Lab21_Artifacts.zip')
    with zipfile.ZipFile(artifact_zip, 'w', zipfile.ZIP_STORED, allowZip64=True) as bundle:
        for item in list(Path('adapters/n21-lora').rglob('*')) + list(Path('out').glob('n21-*.gguf')):
            if item.is_file():
                bundle.write(item, item.as_posix())
    files.download(str(artifact_zip))
''')

notebook = {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                         "kernelspec": {"name": "python3", "display_name": "Python 3"}},
            "cells": cells}
for index, cell in enumerate(cells):
    cell["id"] = f"lab21-complete-{index:02d}"
destination = ROOT / "notebooks" / "Lab21_Colab_Complete.ipynb"
destination.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
bundle_path = ROOT / "Lab21_Colab_Source.zip"
with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_DEFLATED) as bundle:
    for folder in ("labkit", "logix", "steps", "tests", "tools", "data", "submission", "notebooks", "examples"):
        for item in (ROOT / folder).rglob("*"):
            if item.is_file() and "__pycache__" not in item.parts and item.suffix in (".py", ".ps1", ".jsonl", ".md", ".ipynb"):
                bundle.write(item, item.relative_to(ROOT).as_posix())
    for name in ("README.md", "RULES.md", "RUBRIC.md", "SUBMISSION.md", "CHECKPOINTS.md", "TEAM.md", "requirements.txt", "verify.py", ".gitignore"):
        bundle.write(ROOT / name, name)
    bundle.writestr("results/.gitkeep", "")
print(destination)
print(bundle_path, bundle_path.stat().st_size, "bytes")
