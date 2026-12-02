# Scalability Experiments

Addresses faculty feedback item 6. All numbers below are **measured**,
not estimated — reproduce with `python ml/scalability_test.py`. Raw
output: `ml/models/scalability_results.json`.

## What was measured, and why the generator differs from the main dataset

`ml/generate_dataset.py` (used for the ML accuracy results in
`model_comparison.md`) is a per-meter Python loop that injects one of 6
realistic fraud behaviors into each fraudulent meter's history. It is
intentionally realistic, which makes it intentionally slow — it does
not finish in reasonable time at millions of rows.

Scalability testing asks a different question ("how does the *pipeline*
behave as data volume grows?", not "is the model still accurate at
scale?"), so `ml/scalability_test.py` uses a separate, fully vectorized
NumPy/pandas generator that produces the same schema (meter_id,
timestamp, consumption_kwh, voltage, current, power_factor) without the
per-row fraud-injection logic. This is standard practice for throughput
benchmarking — accuracy at scale was already established on the
realistic dataset (5-fold CV in `model_comparison.md`); this experiment
is purely about system performance.

## Test environment

**Important caveat:** these numbers were measured on the sandbox this
project was built in — **1 vCPU, 2GB RAM** — which is far below a real
deployment or even a typical laptop. Treat the absolute numbers as a
lower bound on what real hardware would achieve, and the *shape* of the
scaling curve (how time grows with row count) as the more transferable
result.

## (a) Meter-count scaling

Fixed history length (7 days hourly = 168 readings/meter), increasing
meter count:

| Meters | Rows | Generation | Cleaning | Feature Engineering | Feature Eng. Throughput | Batch Inference | Peak RSS |
|---|---|---|---|---|---|---|---|
| 100 | 16,800 | 0.018s | 0.043s | 0.998s | 16,836 rows/s | 0.070s (237,251 rows/s) | 170 MB |
| 1,000 | 168,000 | 0.193s | 0.412s | 10.17s | 16,517 rows/s | 0.538s (309,221 rows/s) | 283 MB |
| 10,000 | 1,680,000 | 3.29s | 5.06s | 110.0s | 15,270 rows/s | 6.17s (269,653 rows/s) | 1,395 MB |
| 100,000 | 16,800,000 | — | — | — | — | — | **OOM-killed** |

**100,000 meters (16.8M rows) failed** — the OS killed the process for
exceeding the sandbox's 2GB memory limit (confirmed via subprocess
return code -9 / SIGKILL, not a Python-catchable exception). Based on
the observed trend (10,000 meters already used 1.4GB), 16.8M rows would
need on the order of 10-14GB — the script
(`generate_meter_scaled_readings(100_000, days=7)`) is written and
ready to run unmodified on a machine with that much RAM; it just cannot
run here.

**Observed scaling behavior:** feature-engineering throughput is
essentially **flat** at ~15,000-17,000 rows/sec across a 100× increase
in meter count (100 → 10,000 meters) — i.e. feature engineering time
scales linearly (O(n)) with row count on this pipeline, not worse, which
is the desirable case (no accidental quadratic blowup from the
groupby/rolling-window operations). Batch inference throughput is even
more stable (237K-309K rows/sec) since it's dominated by the trained
Random Forest's vectorized `predict_proba`, not per-meter grouping.

## (b) Reading-count scaling — flat 1,000,000 rows

| Rows | Meters | Generation | Cleaning | Feature Engineering | Throughput | Batch Inference | Peak RSS |
|---|---|---|---|---|---|---|---|
| 1,000,000 | 5,000 | 0.82s | 2.58s | 53.56s | 18,670 rows/s | 3.69s (268,257 rows/s) | 1,395 MB |

One million readings processed end-to-end (cleaning + feature
engineering + inference) in **under 60 seconds total** on a single
weak vCPU, consuming under 1.4GB RAM. The feature-engineering throughput
here (18,670 rows/s) is consistent with the meter-count scaling results
above, confirming the pipeline's linear scaling holds regardless of
whether the row growth comes from more meters or more history per
meter.

## What still needs doing

- **100,000 meters / ~16.8M rows**: script is ready
  (`ml/scalability_test.py`, the `generate_meter_scaled_readings(100_000, ...)`
  call already present but currently caught and skipped) — needs a
  machine with more RAM to actually execute. On such a machine, remove
  nothing — just re-run `python ml/scalability_test.py`, it will attempt
  it automatically and this document's table can be filled in.
- These results measure the **data pipeline and inference**, not the
  blockchain recording/verification path at scale (that would mean
  submitting many real transactions to a Hardhat/Ethereum-compatible
  node in a loop, which has its own gas/block-time constraints — see
  `blockchain_performance.md` for single-transaction timing, but a
  "1,000 fraud records recorded on-chain back-to-back" throughput test
  has not been run).
- No multi-core/distributed scaling has been tested — everything above
  is single-process, single-core. Real deployment would likely batch
  predictions and use multiple workers, which these numbers don't
  capture.
