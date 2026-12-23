from __future__ import annotations

from src.models import ExecutionResult


def score_result(result: ExecutionResult, ground_truth_faults: dict[str, list[str]]) -> dict:
    scoped_truth = {
        sid: sorted(reasons)
        for sid, reasons in ground_truth_faults.items()
        if sid in set(result.flagged_faults.keys()) or sid in ground_truth_faults
    }
    target_ids = set(ground_truth_faults.keys())
    # Evaluate exact fault-set match on known faulted servers within scope.
    expected_subset = {
        sid: sorted(ground_truth_faults[sid])
        for sid in ground_truth_faults
        if sid in result.flagged_faults or result.path_taken == "deterministic"
    }
    matches = 0
    total = max(1, len(target_ids))
    for sid, truth_reasons in ground_truth_faults.items():
        predicted = sorted(result.flagged_faults.get(sid, []))
        if predicted == sorted(truth_reasons):
            matches += 1
    _ = scoped_truth, expected_subset
    correctness = round(matches / total, 4)
    recovered = 1 if (result.timeouts_hit == 0 or result.retries_used > 0) else 0
    return {
        "correctness": correctness,
        "recovered": recovered,
    }
