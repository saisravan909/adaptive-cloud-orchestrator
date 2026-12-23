from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TaskRequest:
    task_id: str
    family: str  # config_validation | capacity_diagnostics | fault_investigation
    target_server_ids: list[str]
    complexity: float  # 0.0 to 1.0
    risk: float  # 0.0 to 1.0
    budget_usd: float


@dataclass
class ExecutionResult:
    baseline: str
    path_taken: str
    task_id: str
    family: str
    flagged_faults: dict[str, list[str]]
    policy_violations: int
    timeouts_hit: int
    retries_used: int
    latency_ms: float
    tokens_used: int
    cost_usd: float
    mode: str
