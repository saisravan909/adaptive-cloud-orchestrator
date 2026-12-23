from __future__ import annotations

import random

from src.llm_provider import LiveModelClient
from src.models import ExecutionResult, TaskRequest
from src.paths import run_deterministic, run_multi_agent, run_single_agent


def select_path(task: TaskRequest, current_load: int) -> str:
    if task.family == "config_validation" and task.risk < 0.5:
        return "deterministic"
    if task.complexity >= 0.75 and task.budget_usd >= 0.02 and current_load < 20:
        return "multi_agent"
    return "single_agent"


def execute_adaptive(
    task: TaskRequest,
    fleet_by_id: dict[str, dict],
    policy: dict,
    rng: random.Random,
    timeout_rate: float,
    current_load: int,
    max_retries: int = 1,
    mode: str = "synthetic_stub",
    live_client: LiveModelClient | None = None,
) -> ExecutionResult:
    path = select_path(task, current_load=current_load)
    retries = 0
    result: ExecutionResult

    while True:
        if path == "deterministic":
            result = run_deterministic(task, fleet_by_id, policy, rng, timeout_rate, retries_used=retries)
        elif path == "multi_agent":
            result = run_multi_agent(
                task,
                fleet_by_id,
                policy,
                rng,
                timeout_rate,
                retries_used=retries,
                mode=mode,
                live_client=live_client,
            )
        else:
            result = run_single_agent(
                task,
                fleet_by_id,
                policy,
                rng,
                timeout_rate,
                retries_used=retries,
                mode=mode,
                live_client=live_client,
            )

        # Controller overhead is explicitly included in latency and cost.
        result.latency_ms = round(result.latency_ms + 6.5, 2)
        result.cost_usd = round(result.cost_usd + 0.00015, 6)

        if result.timeouts_hit == 0 or retries >= max_retries:
            break
        retries += 1
        if path == "deterministic":
            path = "single_agent"

    result.path_taken = path
    return result
