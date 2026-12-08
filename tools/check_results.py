"""Independently recompute submitted metrics from each run's live trial records."""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def recompute(run):
    grouped = defaultdict(list)
    for trial in run["trials"]:
        grouped[trial["task_id"]].append(trial)
    assert sorted(grouped) == run["task_ids"]
    assert len(grouped) == run["n_tasks"]
    for trials in grouped.values():
        assert sorted(t["trial"] for t in trials) == list(range(run["k"]))
        assert all(t["prompt_tokens"] > 0 and t["completion_tokens"] >= 0 for t in trials)
    solved = sum(t["ok"] for t in run["trials"])
    total = sum(t["prompt_tokens"] + t["completion_tokens"] for t in run["trials"])
    assert run["pass1"] == round(solved / len(run["trials"]), 4)
    assert run["pass_k"] == round(sum(all(t["ok"] for t in ts) for ts in grouped.values()) / len(grouped), 4)
    assert run["tokens_per_solved"] == (round(total / solved) if solved else None)
    assert run["per_task"] == {tid: sum(t["ok"] for t in ts) for tid, ts in grouped.items()}
    return {"tasks": len(grouped), "trials": len(run["trials"]), "solved": solved, "total_tokens": total}


def main():
    result_dir = ROOT / "results"
    runs = {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for prefix in ("base-", "adapted-", "export-n21-")
            for p in result_dir.glob(prefix + "*.json")}
    assert runs, "no measured runs"
    evidence = {name: recompute(run) for name, run in runs.items()}
    comparison = json.loads((result_dir / "compare.json").read_text(encoding="utf-8"))
    trained = comparison["trained_contract"]
    bases = [r for n, r in runs.items() if n.startswith(f"base-{trained}-")]
    assert {r["mode"] for r in bases} >= {"zero", "few"}
    best = max(bases, key=lambda r: r["pass_k"])
    adapted = runs[f"adapted-{trained}-zero"]
    assert comparison["best_base_prompt"] == best["mode"]
    assert comparison["pass_k"] == {"base_best": best["pass_k"], "adapted": adapted["pass_k"]}
    assert comparison["tokens_per_solved"] == {
        "base_best": best["tokens_per_solved"], "adapted": adapted["tokens_per_solved"]}
    for run in bases + [adapted]:
        assert run["task_ids"] == best["task_ids"]
        assert run["k"] == comparison["k"] and run["temperature"] == best["temperature"]
        assert not set(run["task_ids"]) & set(run["demo_task_ids"])
    regression = comparison["regression"]
    other = regression["contract"]
    rb, ra = runs[f"base-{other}-few"], runs[f"adapted-{other}-few"]
    assert rb["task_ids"] == ra["task_ids"] and rb["k"] == ra["k"] == comparison["k"]
    assert rb["demo_task_ids"] == ra["demo_task_ids"]
    assert regression["base"] == rb["pass_k"] and regression["adapted"] == ra["pass_k"]
    assert regression["delta"] == round(ra["pass_k"] - rb["pass_k"], 4)
    exported = [r for n, r in runs.items() if n.startswith("export-n21-")]
    assert len(exported) >= 2
    for run in exported:
        assert run["task_ids"] == adapted["task_ids"]
        assert run["k"] == adapted["k"] and run["temperature"] == adapted["temperature"]
    summary = json.loads((result_dir / "export.json").read_text(encoding="utf-8"))
    assert summary["same_task_ids"] and summary["template_in_gguf"]
    assert summary["files"][0]["pass_k"] == adapted["pass_k"]
    for item in summary["files"][1:]:
        run = runs["export-" + Path(item["file"]).stem]
        for metric in ("pass_k", "pass1", "format"):
            assert item[metric] == run[metric]
    plan_path = result_dir / "run_plan.json"
    if plan_path.exists():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        assert sorted(plan["task_ids"][trained]) == adapted["task_ids"]
        assert sorted(plan["task_ids"][other]) == rb["task_ids"]
        assert plan["k"] == adapted["k"] and plan["temperature"] == adapted["temperature"]
    out = {"status": "passed", "checks": evidence}
    (result_dir / "integrity_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
