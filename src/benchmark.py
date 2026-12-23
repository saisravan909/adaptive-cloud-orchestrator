from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.controller import execute_adaptive
from src.llm_provider import LiveModelClient, build_live_client_from_env
from src.models import ExecutionResult, TaskRequest
from src.paths import run_deterministic, run_multi_agent, run_single_agent
from src.validator import score_result


def build_tasks(server_ids: list[str], count: int = 120) -> list[TaskRequest]:
    families = ["config_validation", "capacity_diagnostics", "fault_investigation"]
    tasks: list[TaskRequest] = []
    chunk_size = 10
    for i in range(count):
        family = families[i % len(families)]
        start = (i * chunk_size) % len(server_ids)
        targets = [server_ids[(start + j) % len(server_ids)] for j in range(chunk_size)]
        complexity = 0.25 if family == "config_validation" else (0.55 if family == "capacity_diagnostics" else 0.85)
        risk = 0.2 if family == "config_validation" else 0.65
        tasks.append(
            TaskRequest(
                task_id=f"task-{i:03d}",
                family=family,
                target_server_ids=targets,
                complexity=complexity,
                risk=risk,
                budget_usd=0.05,
            )
        )
    return tasks


def run_baseline(
    baseline: str,
    tasks: list[TaskRequest],
    fleet_by_id: dict[str, dict],
    policy: dict,
    seed: int,
    concurrency: int,
    timeout_rate: float,
    mode: str = "synthetic_stub",
    live_client: LiveModelClient | None = None,
) -> list[ExecutionResult]:
    def _worker(idx_task: tuple[int, TaskRequest]) -> ExecutionResult:
        idx, task = idx_task
        rng = random.Random(seed + idx * 17)
        if baseline == "deterministic":
            res = run_deterministic(task, fleet_by_id, policy, rng, timeout_rate)
        elif baseline == "single_agent":
            res = run_single_agent(
                task,
                fleet_by_id,
                policy,
                rng,
                timeout_rate,
                mode=mode,
                live_client=live_client,
            )
        elif baseline == "fixed_multi_agent":
            res = run_multi_agent(
                task,
                fleet_by_id,
                policy,
                rng,
                timeout_rate,
                mode=mode,
                live_client=live_client,
            )
        elif baseline == "adaptive_controller":
            res = execute_adaptive(
                task,
                fleet_by_id,
                policy,
                rng,
                timeout_rate,
                current_load=concurrency,
                mode=mode,
                live_client=live_client,
            )
        else:
            raise ValueError(f"Unknown baseline: {baseline}")
        res.baseline = baseline
        return res

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        return list(pool.map(_worker, enumerate(tasks)))


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * pct
    f = int(k)
    c = min(f + 1, len(ordered) - 1)
    if f == c:
        return ordered[f]
    return ordered[f] + (ordered[c] - ordered[f]) * (k - f)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run synthetic cloud orchestration benchmark.")
    parser.add_argument("--fleet", type=Path, default=Path("data/synthetic_fleet.json"))
    parser.add_argument("--out-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--concurrency", type=int, default=25)
    parser.add_argument("--timeout-rate", type=float, default=0.10)
    parser.add_argument("--tasks", type=int, default=120)
    parser.add_argument(
        "--mode",
        choices=["synthetic_stub", "live"],
        default="synthetic_stub",
        help="Execution mode. Live requires explicit credentials and is never used by default.",
    )
    args = parser.parse_args()

    live_client = build_live_client_from_env() if args.mode == "live" else None

    fleet_data = json.loads(args.fleet.read_text(encoding="utf-8"))
    servers = fleet_data["servers"]
    fleet_by_id = {s["id"]: s for s in servers}
    policy = fleet_data["policy"]
    ground_truth = fleet_data["ground_truth_faults"]

    tasks = build_tasks(list(fleet_by_id.keys()), count=args.tasks)
    baselines = ["deterministic", "single_agent", "fixed_multi_agent", "adaptive_controller"]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    summary_lines = [
        "# Synthetic Benchmark Summary",
        "",
        f"- Mode: `{args.mode}`",
        f"- Seed: `{args.seed}` | Concurrency: `{args.concurrency}` | Injected timeout rate: `{args.timeout_rate:.0%}` | Tasks: `{len(tasks)}`",
        "",
        "| Baseline | Mean Correctness | p95 Latency (ms) | Total Tokens | Total Cost (USD) | Policy Violations | Recovery Rate |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for baseline in baselines:
        results = run_baseline(
            baseline=baseline,
            tasks=tasks,
            fleet_by_id=fleet_by_id,
            policy=policy,
            seed=args.seed,
            concurrency=args.concurrency,
            timeout_rate=args.timeout_rate,
            mode=args.mode,
            live_client=live_client,
        )
        correctness_vals = []
        recovery_vals = []
        latencies = []
        total_tokens = 0
        total_cost = 0.0
        total_violations = 0

        for r in results:
            scores = score_result(r, ground_truth)
            correctness_vals.append(scores["correctness"])
            recovery_vals.append(scores["recovered"])
            latencies.append(r.latency_ms)
            total_tokens += r.tokens_used
            total_cost += r.cost_usd
            total_violations += r.policy_violations
            rows.append(
                {
                    "mode": r.mode,
                    "baseline": r.baseline,
                    "path_taken": r.path_taken,
                    "task_id": r.task_id,
                    "family": r.family,
                    "correctness": scores["correctness"],
                    "recovered": scores["recovered"],
                    "policy_violations": r.policy_violations,
                    "timeouts_hit": r.timeouts_hit,
                    "retries_used": r.retries_used,
                    "latency_ms": r.latency_ms,
                    "tokens_used": r.tokens_used,
                    "cost_usd": round(r.cost_usd, 6),
                }
            )

        summary_lines.append(
            f"| {baseline} | {statistics.mean(correctness_vals):.4f} | {percentile(latencies, 0.95):.2f} | "
            f"{total_tokens} | {total_cost:.4f} | {total_violations} | {statistics.mean(recovery_vals):.2%} |"
        )

    csv_path = args.out_dir / "results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary_path = args.out_dir / "summary.md"
    summary_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    print(summary_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
