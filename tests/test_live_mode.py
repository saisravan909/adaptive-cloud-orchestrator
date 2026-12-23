from __future__ import annotations

import pytest

from data.generate_fleet import generate_fleet
from src.benchmark import build_tasks, run_baseline
from src.llm_provider import build_live_client_from_env


class FakeLiveClient:
    def __init__(self) -> None:
        self.calls = 0

    def classify_and_summarize(self, prompt: str) -> tuple[str, int, float]:
        self.calls += 1
        return '{"status":"ok"}', 120, 0.00024


def test_live_mode_fails_closed_without_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LIVE_MODEL_BASE_URL", raising=False)
    monkeypatch.delenv("LIVE_MODEL_NAME", raising=False)
    monkeypatch.delenv("LIVE_MODEL_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="LIVE_MODEL_BASE_URL"):
        build_live_client_from_env()


def test_live_mode_wiring_with_fake_client() -> None:
    fleet = generate_fleet(seed=42, server_count=100, fault_count=15)
    fleet_by_id = {s["id"]: s for s in fleet["servers"]}
    tasks = build_tasks(list(fleet_by_id.keys()), count=3)
    client = FakeLiveClient()

    results = run_baseline(
        baseline="adaptive_controller",
        tasks=tasks,
        fleet_by_id=fleet_by_id,
        policy=fleet["policy"],
        seed=42,
        concurrency=1,
        timeout_rate=0.0,
        mode="live",
        live_client=client,
    )

    assert len(results) == 3
    assert client.calls > 0
    assert all(r.mode in {"live", "deterministic"} for r in results)
    live_results = [r for r in results if r.mode == "live"]
    assert len(live_results) > 0
    assert all(r.tokens_used > 0 for r in live_results)
