"""
blockchain_throughput_test.py
==============================
Faculty feedback follow-up: measures throughput when many fraud records
are submitted back-to-back (a realistic "clearing a backlog" scenario),
as opposed to blockchain_performance.md's one-at-a-time
record-then-verify timing.

Sends N real recordFraud transactions in a tight loop against a live
local Hardhat chain, with no verification interleaved, and reports
total wall-clock time and effective throughput (tx/sec).
"""
import sys
import os
import time
import json
import statistics

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend", "app", "blockchain"))
from blockchain_client import BlockchainClient  # noqa: E402


def main(n=100, rpc_url="http://127.0.0.1:8545", deployment_path=None):
    deployment_path = deployment_path or os.path.join(
        os.path.dirname(__file__), "..", "deployment.json"
    )
    client = BlockchainClient(rpc_url=rpc_url, deployment_path=deployment_path)
    print(f"Connected: {client.w3.is_connected()}  |  starting record count: {client.get_record_count()}")

    per_tx_times = []
    t_start = time.perf_counter()
    for i in range(n):
        fraud_record = {
            "meter_id": f"B{3000+i}",
            "timestamp": f"2025-04-{(i % 28) + 1:02d}T{(i % 24):02d}:00:00",
            "fraud_probability": 0.7 + (i % 30) * 0.01,
            "risk_score": 70 + (i % 30),
            "risk_level": "HIGH",
            "prediction": "SUSPICIOUS",
        }
        t0 = time.perf_counter()
        client.record_fraud(fraud_record)
        per_tx_times.append(time.perf_counter() - t0)
    total_time = time.perf_counter() - t_start

    result = {
        "n_transactions": n,
        "total_time_sec": round(total_time, 3),
        "throughput_tx_per_sec": round(n / total_time, 2),
        "per_tx_mean_ms": round(statistics.mean(per_tx_times) * 1000, 2),
        "per_tx_std_ms": round(statistics.stdev(per_tx_times) * 1000, 2),
        "per_tx_min_ms": round(min(per_tx_times) * 1000, 2),
        "per_tx_max_ms": round(max(per_tx_times) * 1000, 2),
        "final_record_count": client.get_record_count(),
    }
    print(json.dumps(result, indent=2))

    out_path = os.path.join(os.path.dirname(__file__), "..", "..", "ml", "models", "blockchain_throughput_results.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nSaved to {out_path}")
    return result


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    main(n=n)
