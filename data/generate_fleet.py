from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def generate_fleet(seed: int = 42, server_count: int = 100, fault_count: int = 15) -> dict:
    rng = random.Random(seed)
    regions = ["us-east-1", "us-west-2", "eu-central-1"]
    roles = ["web", "api", "worker", "db-replica"]
    expected_tls = "TLSv1.3"
    expected_ssh = "key-only"

    fault_indices = set(rng.sample(range(server_count), k=fault_count))
    servers: list[dict] = []
    ground_truth_faults: dict[str, list[str]] = {}

    for idx in range(server_count):
        server_id = f"srv-{idx:03d}"
        role = roles[idx % len(roles)]
        region = regions[idx % len(regions)]
        cpu_pct = round(rng.uniform(12.0, 94.0), 1)
        mem_pct = round(rng.uniform(20.0, 92.0), 1)
        queue_depth = rng.randint(0, 45)

        tls_version = expected_tls
        ssh_mode = expected_ssh
        firewall_open = False
        drift_reasons: list[str] = []

        if idx in fault_indices:
            fault_type = idx % 3
            if fault_type == 0:
                tls_version = "TLSv1.0"
                drift_reasons.append("outdated_tls")
            elif fault_type == 1:
                ssh_mode = "password-enabled"
                drift_reasons.append("weak_ssh")
            else:
                firewall_open = True
                drift_reasons.append("open_ingress_22")
            ground_truth_faults[server_id] = drift_reasons

        servers.append(
            {
                "id": server_id,
                "role": role,
                "region": region,
                "telemetry": {
                    "cpu_pct": cpu_pct,
                    "mem_pct": mem_pct,
                    "queue_depth": queue_depth,
                },
                "config": {
                    "tls_version": tls_version,
                    "ssh_mode": ssh_mode,
                    "firewall_open": firewall_open,
                },
            }
        )

    return {
        "seed": seed,
        "policy": {
            "expected_tls": expected_tls,
            "expected_ssh": expected_ssh,
            "max_cpu_pct": 85.0,
            "max_queue_depth": 30,
        },
        "servers": servers,
        "ground_truth_faults": ground_truth_faults,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic cloud fleet.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--servers", type=int, default=100)
    parser.add_argument("--faults", type=int, default=15)
    parser.add_argument("--out", type=Path, default=Path("data/synthetic_fleet.json"))
    args = parser.parse_args()

    payload = generate_fleet(seed=args.seed, server_count=args.servers, fault_count=args.faults)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {len(payload['servers'])} servers ({len(payload['ground_truth_faults'])} faults) to {args.out}")


if __name__ == "__main__":
    main()
