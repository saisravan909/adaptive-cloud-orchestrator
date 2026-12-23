from data.generate_fleet import generate_fleet
from src.benchmark import build_tasks, run_baseline
from src.validator import score_result


def test_synthetic_fleet_and_baselines():
    fleet = generate_fleet(seed=42, server_count=100, fault_count=15)
    assert len(fleet["servers"]) == 100
    assert len(fleet["ground_truth_faults"]) == 15

    fleet_by_id = {s["id"]: s for s in fleet["servers"]}
    tasks = build_tasks(list(fleet_by_id.keys()), count=12)

    results = run_baseline(
        baseline="adaptive_controller",
        tasks=tasks,
        fleet_by_id=fleet_by_id,
        policy=fleet["policy"],
        seed=42,
        concurrency=4,
        timeout_rate=0.10,
    )
    assert len(results) == 12
    scored = [score_result(r, fleet["ground_truth_faults"]) for r in results]
    assert all(0.0 <= s["correctness"] <= 1.0 for s in scored)
