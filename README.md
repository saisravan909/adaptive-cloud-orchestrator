# Adaptive Cloud Agentic Orchestrator

[![Synthetic Orchestration Benchmark](https://github.com/saisravan909/adaptive-cloud-orchestrator/actions/workflows/benchmark.yml/badge.svg)](https://github.com/saisravan909/adaptive-cloud-orchestrator/actions/workflows/benchmark.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)
[![Data Mode: Synthetic Stub](https://img.shields.io/badge/Data-Synthetic%20Stub-087B79.svg)](data/generate_fleet.py)
[![Conference Demo: Linux Foundation](https://img.shields.io/badge/Demo-Linux%20Foundation%20Ready-15243F.svg)](#linux-conference-demo-flow)

Reproducible synthetic-data benchmark testing when cloud infrastructure operations warrant deterministic automation, a single agent, fixed multi-agent coordination, or an adaptive controller.

## Status and Integrity

- Prototype benchmark running in `synthetic_stub` mode with no live LLM calls and no production cloud connectivity.
- All fleet data (`data/synthetic_fleet.json`) and benchmark artifacts (`outputs/results.csv`, `outputs/summary.md`) are generated deterministically by code and GitHub Actions.
- Any future live-model runs must be logged separately from synthetic stub runs.

## Baselines Compared

| Baseline | Execution Mode | Primary Trade-off Evaluated |
| --- | --- | --- |
| `deterministic` | Scripted policy and configuration checks | Baseline correctness without model or coordination overhead |
| `single_agent` | Single tool-using agent approximation | Added inference tokens and latency vs. scripted checks |
| `fixed_multi_agent` | Preset multi-role coordination path | Fan-out communication overhead and verification cost |
| `adaptive_controller` | Workload-aware routing with bounded retries | Net correctness, p95 latency, cost, and recovery with controller overhead accounted |

## Repository Layout

```text
adaptive-cloud-orchestrator/
├── .github/
│   └── workflows/
│       └── benchmark.yml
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
