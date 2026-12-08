"""Reproducible LogiX split, filtering, lengths and random PASS trajectory checks."""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from transformers import AutoTokenizer
from labkit import data
from labkit.train import Config, build_dataset
from logix.tasks import build_db, check_tool_episode, check_sql
from logix.world import clone, call_tool


def main():
    tokenizer = AutoTokenizer.from_pretrained(sys.argv[1] if len(sys.argv) > 1 else "Qwen/Qwen3-0.6B")
    tasks = data.load_tasks()
    by_id = {t["task_id"]: t for t in tasks}
    pool, counts = data.load_pool()
    features, report = build_dataset(tokenizer, Config())
    rows = [r for p in pool if p["contract"] == "tool" for r in data.decision_rows(p)]
    data.assert_no_leak(rows, tasks)
    train_ids = {r["task_id"] for r in rows}
    dev_ids = {t["task_id"] for t in tasks if t["split"] == "dev"}
    sql_train = {t["gold_sql"] for t in tasks if t["contract"] == "sql" and t["split"] == "train"}
    sql_dev = {t["gold_sql"] for t in tasks if t["contract"] == "sql" and t["split"] == "dev"}
    world = build_db()
    checked = []
    for trajectory in random.Random(21).sample(pool, 10):
        task = by_id[trajectory["task_id"]]
        if task["contract"] == "tool":
            db = clone(world)
            for message in trajectory["messages"]:
                for call in message.get("tool_calls", []):
                    fn = call["function"]
                    call_tool(db, fn["name"], fn["arguments"])
            verdict = check_tool_episode(world, task, trajectory["messages"], db)
            db.close()
        else:
            verdict = check_sql(world, task, trajectory["messages"][-1]["content"])
        checked.append({"task_id": task["task_id"], "contract": task["contract"],
                        "user": task["user"], "verdict": verdict.as_dict(), "messages": trajectory["messages"]})
    out = {
        "seed": 21, "pool": counts, "training": report,
        "tasks_by_split_contract": dict(Counter(f"{t['split']}/{t['contract']}" for t in tasks)),
        "training_task_count": len(train_ids), "dev_task_count": len(dev_ids),
        "train_dev_task_overlap": sorted(train_ids & dev_ids),
        "sql_gold_group_overlap": sorted(sql_train & sql_dev),
        "training_lengths": data.token_stats([len(f["input_ids"]) for f in features]),
        "files_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in (ROOT / "data").glob("*.jsonl")},
        "random_pass_checks": checked,
    }
    assert all(t["verdict"]["ok"] for t in checked)
    (ROOT / "results" / "data_audit.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "random_pass_checks"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
