from __future__ import annotations

from src.models import ExecutionResult


def score_result(result: ExecutionResult, ground_truth_faults: dict[str, object]) -> dict[str, float]:
    """Score a task result against fleet ground-truth faults with safe fallbacks.

    `ExecutionResult` does not store `target_server_ids`, so slice-level
    filtering cannot be read from the result object directly. This scorer
    handles both list-valued and string-valued fault maps safely and
    computes recovery from timeout/retry state.
    """
    target_ids = getattr(result, "target_server_ids", None)
    slice_ids = set(target_ids) if target_ids else None

    expected_faults: dict[str, set[str]] = {}
    for server_id, raw_faults in ground_truth_faults.items():
        if slice_ids is not None and server_id not in slice_ids:
            continue
        if isinstance(raw_faults, (list, tuple, set)):
            fault_set = {str(item) for item in raw_faults}
        else:
            fault_set = {str(raw_faults)}
        expected_faults[server_id] = fault_set

    findings = getattr(result, "findings", None) or {}
    if not expected_faults:
        correctness = 1.0 if not findings else 0.0
    else:
        matched = 0
        for server_id, expected_set in expected_faults.items():
            observed = findings.get(server_id)
            if observed is None:
                continue
            if isinstance(observed, (list, tuple, set)):
                observed_set = {str(item) for item in observed}
                if observed_set & expected_set:
                    matched += 1
            elif str(observed) in expected_set:
                matched += 1

        extra_findings = (
            sum(1 for server_id in findings if server_id not in slice_ids)
            if slice_ids is not None
            else 0
        )
        raw_score = (matched - 0.25 * extra_findings) / len(expected_faults)
        correctness = max(0.0, min(1.0, raw_score))

    recovered = 1.0 if result.timeouts_hit == 0 or result.retries_used > 0 else 0.0
    return {
        "correctness": round(correctness, 4),
        "recovered": round(recovered, 4),
    }
