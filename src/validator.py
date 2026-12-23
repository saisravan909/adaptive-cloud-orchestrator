from __future__ import annotations

from src.models import ExecutionResult


def score_result(result: ExecutionResult, ground_truth_faults: dict[str, str]) -> dict[str, float]:
    """Score a task result against faults inside its assigned server slice.

    Each task inspects a 10-server slice (`target_server_ids`). Grading against
    the intersection of `target_server_ids` and `ground_truth_faults` prevents
    fleet-wide denominator dilution while preserving deterministic scoring.
    """
    slice_ids = set(result.target_server_ids)
    expected_faults = {
        server_id: fault_type
        for server_id, fault_type in ground_truth_faults.items()
        if server_id in slice_ids
    }

    if not expected_faults:
        correctness = 1.0 if not result.findings else 0.0
        recovered = 1.0 if result.timeouts_hit == 0 or result.retries_used > 0 else 0.0
        return {"correctness": round(correctness, 4), "recovered": round(recovered, 4)}

    matched = 0
    for server_id, expected_fault in expected_faults.items():
        if result.findings.get(server_id) == expected_fault:
            matched += 1

    # Penalize false positives outside the assigned slice or unverified findings.
    extra_findings = sum(1 for server_id in result.findings if server_id not in slice_ids)
    raw_score = (matched - 0.25 * extra_findings) / len(expected_faults)
    correctness = max(0.0, min(1.0, raw_score))

    recovered = 1.0 if result.timeouts_hit == 0 or result.retries_used > 0 else 0.0
    return {
        "correctness": round(correctness, 4),
        "recovered": round(recovered, 4),
    }
