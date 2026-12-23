from __future__ import annotations

import json
import random
import time

from src.llm_provider import LiveModelClient
from src.models import ExecutionResult, TaskRequest


def _simulate_tool_call(rng: random.Random, timeout_rate: float) -> tuple[bool, float]:
    """Returns (timed_out, extra_latency_ms)."""
    if rng.random() < timeout_rate:
        return True, 180.0
    return False, rng.uniform(4.0, 12.0)


def run_deterministic(
    task: TaskRequest,
    fleet_by_id: dict[str, dict],
    policy: dict,
    rng: random.Random,
    timeout_rate: float,
    retries_used: int = 0,
) -> ExecutionResult:
    start = time.perf_counter()
    flagged: dict[str, list[str]] = {}
    timeouts = 0
    extra_ms = 0.0
    violations = 0

    for sid in task.target_server_ids:
        timed_out, dt = _simulate_tool_call(rng, timeout_rate)
        extra_ms += dt
        if timed_out:
            timeouts += 1
            continue
        server = fleet_by_id[sid]
        cfg = server["config"]
        reasons: list[str] = []
        if cfg["tls_version"] != policy["expected_tls"]:
            reasons.append("outdated_tls")
        if cfg["ssh_mode"] != policy["expected_ssh"]:
            reasons.append("weak_ssh")
        if cfg["firewall_open"]:
            reasons.append("open_ingress_22")
        if reasons:
            flagged[sid] = reasons

    elapsed_ms = (time.perf_counter() - start) * 1000.0 + extra_ms + (retries_used * 25.0)
    return ExecutionResult(
        baseline="",
        path_taken="deterministic",
        task_id=task.task_id,
        family=task.family,
        flagged_faults=flagged,
        policy_violations=violations,
        timeouts_hit=timeouts,
        retries_used=retries_used,
        latency_ms=round(elapsed_ms, 2),
        tokens_used=0,
        cost_usd=round(0.0002 * len(task.target_server_ids), 6),
        mode="deterministic",
    )


def _live_agent_metrics(
    task: TaskRequest,
    flagged: dict[str, list[str]],
    role_label: str,
    live_client: LiveModelClient,
) -> tuple[int, float, float]:
    prompt = json.dumps(
        {
            "role": role_label,
            "task_id": task.task_id,
            "family": task.family,
            "flagged_count": len(flagged),
        }
    )
    t0 = time.perf_counter()
    _, tokens, cost = live_client.classify_and_summarize(prompt)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return tokens, cost, elapsed_ms


def run_single_agent(
    task: TaskRequest,
    fleet_by_id: dict[str, dict],
    policy: dict,
    rng: random.Random,
    timeout_rate: float,
    retries_used: int = 0,
    mode: str = "synthetic_stub",
    live_client: LiveModelClient | None = None,
) -> ExecutionResult:
    base = run_deterministic(task, fleet_by_id, policy, rng, timeout_rate, retries_used=retries_used)
    if mode == "live":
        if live_client is None:
            raise ValueError("live_client is required when mode='live'")
        tokens, live_cost, live_ms = _live_agent_metrics(task, base.flagged_faults, "single_agent", live_client)
        return ExecutionResult(
            baseline="",
            path_taken="single_agent",
            task_id=task.task_id,
            family=task.family,
            flagged_faults=base.flagged_faults,
            policy_violations=base.policy_violations,
            timeouts_hit=base.timeouts_hit,
            retries_used=retries_used,
            latency_ms=round(base.latency_ms + live_ms, 2),
            tokens_used=tokens,
            cost_usd=round(base.cost_usd + live_cost, 6),
            mode="live",
        )
    if mode != "synthetic_stub":
        raise ValueError(f"Unsupported mode: {mode}")

    tokens = 420 * max(1, len(task.target_server_ids) // 4)
    return ExecutionResult(
        baseline="",
        path_taken="single_agent",
        task_id=task.task_id,
        family=task.family,
        flagged_faults=base.flagged_faults,
        policy_violations=base.policy_violations,
        timeouts_hit=base.timeouts_hit,
        retries_used=retries_used,
        latency_ms=round(base.latency_ms + 38.0 + rng.uniform(0, 12.0), 2),
        tokens_used=tokens,
        cost_usd=round(base.cost_usd + tokens * 0.000003, 6),
        mode="synthetic_stub",
    )


def run_multi_agent(
    task: TaskRequest,
    fleet_by_id: dict[str, dict],
    policy: dict,
    rng: random.Random,
    timeout_rate: float,
    retries_used: int = 0,
    mode: str = "synthetic_stub",
    live_client: LiveModelClient | None = None,
) -> ExecutionResult:
    base = run_deterministic(task, fleet_by_id, policy, rng, timeout_rate, retries_used=retries_used)
    if mode == "live":
        if live_client is None:
            raise ValueError("live_client is required when mode='live'")
        total_tokens = 0
        total_cost = 0.0
        total_ms = 0.0
        for role in ("planner", "inspector", "verifier"):
            tok, cost, ms = _live_agent_metrics(task, base.flagged_faults, role, live_client)
            total_tokens += tok
            total_cost += cost
            total_ms += ms
        return ExecutionResult(
            baseline="",
            path_taken="multi_agent",
            task_id=task.task_id,
            family=task.family,
            flagged_faults=base.flagged_faults,
            policy_violations=base.policy_violations,
            timeouts_hit=base.timeouts_hit,
            retries_used=retries_used,
            latency_ms=round(base.latency_ms + total_ms, 2),
            tokens_used=total_tokens,
            cost_usd=round(base.cost_usd + total_cost, 6),
            mode="live",
        )
    if mode != "synthetic_stub":
        raise ValueError(f"Unsupported mode: {mode}")

    tokens = 1450 * max(1, len(task.target_server_ids) // 3)
    coord_ms = 115.0 + rng.uniform(10.0, 35.0)
    return ExecutionResult(
        baseline="",
        path_taken="multi_agent",
        task_id=task.task_id,
        family=task.family,
        flagged_faults=base.flagged_faults,
        policy_violations=base.policy_violations,
        timeouts_hit=base.timeouts_hit,
        retries_used=retries_used,
        latency_ms=round(base.latency_ms + coord_ms, 2),
        tokens_used=tokens,
        cost_usd=round(base.cost_usd + tokens * 0.000003 + 0.004, 6),
        mode="synthetic_stub",
    )
