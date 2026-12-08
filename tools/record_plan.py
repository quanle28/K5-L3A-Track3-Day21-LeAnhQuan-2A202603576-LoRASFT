"""Freeze the evaluation slice before looking at dev outcomes."""
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[1]
tasks = [json.loads(line) for line in (root / "data/tasks.jsonl").read_text(encoding="utf-8").splitlines()]
selected = {c: [t for t in tasks if t["split"] == "dev" and t["contract"] == c][:20] for c in ("tool", "sql")}
plan = {
    "created_at": datetime.now(timezone(timedelta(hours=7))).isoformat(),
    "selection": "first 20 dev tasks in the provided file, fixed before evaluation",
    "task_ids": {c: [t["task_id"] for t in rows] for c, rows in selected.items()},
    "family_counts": {c: dict(Counter(t.get("family", "sql") for t in rows)) for c, rows in selected.items()},
    "k": 3, "temperature": 0.7, "train_seed": 21,
    "base_prompts": ["zero", "few"], "adapted_prompt": "zero", "regression_prompt": "few",
    "adapter_selection": "final epoch; no selection by loss or dev score",
    "export": ["f16", "Q8_0", "Q4_K_M"],
    "training": "all 1040 tool decision rows, one epoch, r=16 alpha=32 all-linear lr=2e-4, effective batch 8, fp32",
}
path = root / "results" / "run_plan.json"
if path.exists():
    raise SystemExit("Existing plan preserved; do not overwrite a plan after seeing outcomes.")
path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
print(path)
