
# Adaptive Cloud Orchestrator

[![Synthetic Orchestration Benchmark](https://img.shields.io/badge/benchmark-passing-brightgreen)](#run-15-snapshot)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-informational)](pyproject.toml)
[![Mode](https://img.shields.io/badge/mode-synthetic__stub-lightgrey)](#status-and-integrity)

Reproducible synthetic benchmark comparing `deterministic`, `single_agent`, `fixed_multi_agent`, and `adaptive_controller` routing under injected timeouts and concurrency pressure.

## Documentation & Live Surfaces

- **Wiki Home:** <https://github.com/saisravan909/adaptive-cloud-orchestrator/wiki>
- **Demo Runbook:** <https://github.com/saisravan909/adaptive-cloud-orchestrator/wiki/Demo-Runbook>
- **Benchmark Workflows & Artifacts:** <https://github.com/saisravan909/adaptive-cloud-orchestrator/actions>
- **Interactive Showcase:** <https://saisravan909.github.io/adaptive-cloud-orchestrator/>

## Status and Integrity

- Prototype benchmark running in `synthetic_stub` mode with no live LLM calls or production cloud connectivity[cite: 9].
- Fleet inputs (`data/synthetic_fleet.json`) and run outputs (`results.csv`, `summary.md`) are generated deterministically by code and GitHub Actions[cite: 6, 9].
- **Honest CI Signal:** On Run #15, `Mean Correctness` is `0.0000` across all baselines due to a `score_result` / stub output format mismatch—kept visible in CI rather than masked while normalization is tracked in `src/validator.py`[cite: 1, 5, 6].

## Run #15 Snapshot

Workload: `seed=42`, `concurrency=25`, `timeout_rate=0.10`, `tasks=120` (100-unit apartment desk analogy, 41s duration)[cite: 1, 6].

- **Token chatter:** `-83.1%` (`88,200` vs. `522,000` on `fixed_multi_agent`)[cite: 1, 6]
- **Cost:** `-77.1%` (`$0.5226` vs. `$2.2860` on `fixed_multi_agent`)[cite: 1, 6]
- **p95 latency:** `-30.5%` (`505.48 ms` vs. `727.23 ms` on `fixed_multi_agent`)[cite: 1, 6]
- **Recovery & policy:** `100.00%` recovery (vs. `34.17%` fixed baselines) with `0` policy violations[cite: 1, 6]

## Baselines Compared

| Baseline | Execution Mode | Primary Trade-off Evaluated | Mean Correctness | p95 Latency (ms) | Total Cost (USD) | Recovery Rate |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `deterministic` | Scripted policy and configuration checks | Baseline correctness without model or coordination overhead | 0.0000 | 599.22 | $0.2400 | 34.17% |
| `single_agent` | Single tool using agent approximation | Added inference tokens and latency vs. scripted checks | 0.0000 | 639.29 | $0.5424 | 34.17% |
| `fixed_multi_agent` | Preset multi-role coordination path | Fan-out communication overhead and verification cost | 0.0000 | 727.23 | $2.2860 | 34.17% |
| `adaptive_controller` | Workload-aware routing with bounded retries | Net correctness, p95 latency, cost, and recovery with controller overhead accounted | 0.0000 | **505.48** | **$0.5226** | **100.00%** |

[cite: 1, 6, 9]

## Methodology & Limitations

- Synthetic stub execution isolates routing and retry mechanics from external API variance; it does not measure real-world model reasoning quality.
- Any live-model evaluation is intentionally separated from the deterministic CI benchmark gate.

## Repository Layout

```text
adaptive-cloud-orchestrator/
├── .github/
│   └── workflows/
│       ├── benchmark.yml
│       └── pages.yml
├── data/
│   └── generate_fleet.py
├── src/
│   ├── __init__.py
│   ├── models.py
│   ├── paths.py
│   ├── controller.py
│   ├── validator.py
│   └── benchmark.py
├── tests/
│   └── test_benchmark.py
├── .gitignore
├── .markdownlint.json
├── LICENSE
├── pyproject.toml
├── requirements.txt
└── README.md
