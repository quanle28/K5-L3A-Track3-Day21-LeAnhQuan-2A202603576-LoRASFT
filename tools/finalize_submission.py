"""Write the submission from measured artifacts only; never invent a missing measurement."""
import hashlib
import importlib.metadata
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def main():
    if (ROOT / "results" / "colab_import.json").exists():
        raise SystemExit("Imported Colab results: preserve the original REPORT/manifest; do not mix with local weights.")
    c = read("results/compare.json")
    e = read("results/export.json")
    mask = read("results/mask_audit.json")
    audit = read("results/data_audit.json")
    meta = read("adapters/n21-lora/train_meta.json")
    (ROOT / "results" / "train_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    cfg = meta["config"]
    base = read(f"results/base-tool-{c['best_base_prompt']}.json")
    ad = read("results/adapted-tool-zero.json")
    rb = read("results/base-sql-few.json")
    ra = read("results/adapted-sql-few.json")
    tok = lambda n: "Không xác định (không trial PASS)" if n is None else f"{n:,}"
    delta = c["pass_k"]["adapted"] - c["pass_k"]["base_best"]
    verdict = "cao hơn" if delta > 0 else "thấp hơn" if delta < 0 else "bằng"
    exported = "\n".join(f"| {f['file']} | {f['size_mb'] if f['size_mb'] is not None else '—'} | {f['pass_k']:.2f} |"
                         for f in e["files"])
    deltas = ", ".join(f"{f['file']}: {(f['pass_k'] - e['files'][0]['pass_k']) * 100:+.2f} điểm %"
                       for f in e["files"][1:])
    log = meta["loss_log"]
    report = f"""# LAB 21 · Báo cáo

**Lê Anh Quân · 2A202603576 · L3A · bài cá nhân · đường LogiX.** Model Qwen/Qwen3-0.6B; adapter **live**, tự train trong phiên làm bài; mọi phép đánh giá đều chạy thật. Máy: {platform.system()} · {meta['device']['note']}. Repo: [K5-L3A-Track3-Day21-LeAnhQuan-2A202603576-LoRASFT](https://github.com/quanle28/K5-L3A-Track3-Day21-LeAnhQuan-2A202603576-LoRASFT). Công cụ AI đã dùng: **OpenAI Codex** (code, vận hành thí nghiệm, phân tích và soạn báo cáo); thành viên cần đọc hiểu kết luận trước khi nộp.

## 1 · Mask audit
Decision {mask['step']} của {mask['task_id']} mang loss ở {mask['n_supervised']}/{mask['n_tokens']} token ({100 * mask['n_supervised'] / mask['n_tokens']:.2f}%): tool-call cuối và EOS. Tool result, system/user và lịch sử là context; inference prefix khớp train. Mode everything tính loss cả context; render nguyên trajectory chỉ khớp lượt cuối. Chi tiết: `submission/mask_audit.md`.

## 2 · Dữ liệu và train
Pool {audit['pool']['read']} → {audit['pool']['after_verdict_filter']} PASS → {audit['pool']['after_dedupe']} sau khử trùng (cả hai contract); chỉ contract **tool** được train. Dùng **{meta['dataset']['rows']} decision row**, {meta['dataset']['tokens']:,} token, {meta['dataset']['supervised_tokens']:,} token mang loss. Tách theo task ID: overlap train/dev = {len(audit['train_dev_task_overlap'])}; overlap nhóm SQL gold = {len(audit['sql_gold_group_overlap'])}. Không cắt dòng quá dài; chấm lại cả 10 trajectory ngẫu nhiên đều PASS (`data_audit.json`).

LoRA r={cfg['r']}, α={cfg['alpha']}, dropout={cfg['dropout']}, target={cfg['target_modules']}, lr={cfg['lr']}, epoch={cfg['epochs']}, batch={cfg['batch_size']}, effective batch={cfg['effective_batch']}, warmup={cfg['warmup_steps']}, max length={cfg['max_length']}, seed={cfg['seed']}. {meta['trainable_params']:,} tham số học; **{meta['steps']} bước, {meta['wall_s'] / 60:.2f} phút**. Loss đầu/cuối {log[0]['loss']:.4f}/{log[-1]['loss']:.4f} phản ánh khớp token train, chưa chứng minh hoàn thành task. Dùng logits chọn vị trí mang loss để vừa VRAM; test xác nhận loss và gradient bằng tính đầy đủ. Cấu hình chính được chốt theo smoke, không chọn theo điểm dev.

## 3 · Base vs adapted (k = {c['k']})
Mỗi contract dùng {base['n_tasks']} dev task đầu tiên, cùng ID và temperature={base['temperature']}; base thử zero/few (4 example từ train), chọn pass^k cao nhất. SQL dùng cùng prompt few ở hai phía. Trial, token của cả lượt hỏng và nguyên nhân lỗi được lưu trong các JSON.

| Run | Prompt | pass^k | Token / solved |
|---|---|---|---|
| Base tốt nhất | {base['mode']} | {base['pass_k']:.2f} | {tok(base['tokens_per_solved'])} |
| Adapted | zero | {ad['pass_k']:.2f} | {tok(ad['tokens_per_solved'])} |
| Regression SQL: base → adapted | few → few | {rb['pass_k']:.2f} → {ra['pass_k']:.2f} | {tok(rb['tokens_per_solved'])} → {tok(ra['tokens_per_solved'])} |

**Kết luận:** adapted {verdict} baseline mạnh nhất đã thử trên tool ({delta * 100:+.2f} điểm phần trăm); regression SQL thay đổi {c['regression']['delta'] * 100:+.2f} điểm phần trăm. pass^k là tỷ lệ task PASS cả {c['k']} trial, không phải xác suất có ít nhất một lần đúng. Token/solved chia tổng prompt+output của mọi trial cho số trial PASS; không suy ra tiết kiệm nếu mẫu không có PASS. Xem `results/summary.md` và `results/error_analysis.md`.

## 4 · Export và round-trip
Merge W + α/r·BA → GGUF f16 → Q8_0/Q4_K_M bằng llama.cpp b12977, chạy llama-server với Jinja và enable_thinking=false; cùng task ID, k và nhiệt độ như HF.

| File | MB | pass^k |
|---|---|---|
{exported}

Template trong GGUF: {e['template_in_gguf']}; cùng task ID: {e['same_task_ids']}. Chênh lệch so HF: {deltas}. Sampling/backend và làm tròn khi merge có thể góp phần vào chênh lệch, không quy hết cho quantization.

## 5 · Giới hạn và artifact
Chỉ một seed train và dev slice nhỏ trong một thế giới synthetic; chưa có test set độc lập hay khoảng tin cậy. Chọn prompt tốt nhất trên chính dev tạo thiên lệch lựa chọn; chưa thử many-shot. Checker hữu hạn và kết quả trên một database không chứng minh SQL đúng tổng quát. Không thực hiện bonus sweep hay export bỏ template kwargs. Các smoke bị dừng chỉ là log chẩn đoán, không thay cho run chính.

Artifact cục bộ: [adapter](../adapters/n21-lora/adapter_config.json), [GGUF f16](../out/n21-f16.gguf), [Q8_0](../out/n21-Q8_0.gguf), [Q4_K_M](../out/n21-Q4_K_M.gguf); SHA-256 trong `results/artifact_manifest.json`. Các tệp lớn được gitignore theo đề. **Chưa có link HF/Drive công khai; cần tải các artifact lên HF/Drive và thay dòng này bằng link trước khi nộp.** Chưa xác nhận nộp LMS. Danh tính trong TEAM suy ra từ tên repo. Đây là các việc bàn giao còn lại, không phải phép đo đã hoàn tất.
"""
    (ROOT / "submission" / "REPORT.md").write_text(report, encoding="utf-8")
    runs = [("base-zero", read("results/base-tool-zero.json")), ("base-few", read("results/base-tool-few.json")),
            ("adapted-zero", ad), ("base-SQL", rb), ("adapted-SQL", ra)]
    lines = ["# Phân tích lỗi từ run thật", "", "Số đếm bên dưới là số trial thất bại theo lý do checker, không phải số task.", ""]
    for name, run in runs:
        lines.extend([f"## {name}", "", f"pass^1={run['pass1']}; pass^k={run['pass_k']}; format={run['format']}.", "",
                      "| Lý do checker | Số trial |", "|---|---|"])
        lines.extend(f"| {reason} | {count} |" for reason, count in run["failures"])
        lines.extend(["", "Ví dụ (lấy từ samples có sẵn, không chọn lại để làm đẹp kết quả):", ""])
        for sample in run["samples"]:
            lines.append(f"- `{sample['task_id']}`: {sample['verdict']['ok']} — {sample['verdict']['reason']}.")
        lines.append("")
    (ROOT / "results" / "error_analysis.md").write_text("\n".join(lines), encoding="utf-8")
    files = list((ROOT / "adapters" / "n21-lora").glob("*")) + list((ROOT / "out").glob("n21-*.gguf"))
    manifest = []
    for file in files:
        if file.is_file():
            digest = hashlib.sha256()
            with file.open("rb") as stream:
                for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
                    digest.update(chunk)
            manifest.append({"path": file.relative_to(ROOT).as_posix(), "bytes": file.stat().st_size, "sha256": digest.hexdigest()})
    (ROOT / "results" / "artifact_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    environment = {"python": sys.version, "platform": platform.platform(),
                   "packages": {p: importlib.metadata.version(p) for p in ("torch", "transformers", "peft", "accelerate", "gguf")},
                   "model": "Qwen/Qwen3-0.6B", "model_revision": "c1899de289a04d12100db370d81485cdf75e47ca",
                   "llama_cpp": "b12977", "hub_kernels": "disabled (USE_HUB_KERNELS=NO)"}
    (ROOT / "results" / "environment.json").write_text(json.dumps(environment, indent=1), encoding="utf-8")
    print("Wrote REPORT, error analysis, training metadata, artifact hashes and environment provenance.")


if __name__ == "__main__":
    main()
