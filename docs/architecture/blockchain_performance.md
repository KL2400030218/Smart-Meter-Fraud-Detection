# Blockchain Performance

Completes the metric list from faculty feedback item 5 (blockchain
transactions, storage, verification time) that isn't a property of the
ML model, so it's measured separately from `model_comparison.md`.

All numbers below are from **15 real transactions** sent to an actual
running local Hardhat chain (not simulated/estimated) via
`backend/app/blockchain/blockchain_client.py`, timed end-to-end
including the JSON-RPC round trip and waiting for the transaction
receipt.

## Method

```python
client = BlockchainClient(rpc_url="http://127.0.0.1:8545", ...)
for i in range(15):
    t0 = time.perf_counter()
    result = client.record_fraud(fraud_record)      # sends real tx, waits for receipt
    record_time = time.perf_counter() - t0

    t0 = time.perf_counter()
    client.verify(fraud_record, result["on_chain_record_id"])  # re-hash + on-chain read + compare
    verify_time = time.perf_counter() - t0
```

## Results (N = 15 transactions, local Hardhat chain, chain ID 31337)

| Operation | Mean | Std Dev | Min | Max |
|---|---|---|---|---|
| `recordFraud` transaction (submit + wait for receipt) | 23.8 ms | 2.9 ms | 21.4 ms | 31.6 ms |
| Verification (re-hash + on-chain read + compare) | 7.6 ms | 1.4 ms | 6.8 ms | 11.7 ms |

## Storage

- **SHA-256 hash**: 64 hex characters (256 bits) — fixed size regardless
  of the underlying record's content.
- **Deployed contract bytecode**: 2,392 bytes on-chain (one-time cost,
  not per-record).
- **Per-record on-chain storage** (`FraudRecord` struct: `meterId`,
  `riskScore`, `status`, `dataHash`, `timestamp`): approximately 7 EVM
  storage slots (~224 bytes) per record — dominated by the 64-byte hash
  field (3 slots) and four 32-byte fields for the short strings and
  integers.
- **Off-chain (PostgreSQL) storage per `blockchain_records` row**:
  the same hash plus the transaction hash (66 chars), block number, and
  status fields — negligible compared to the actual fraud-prediction
  record it references.

## Burst throughput (many transactions back-to-back)

The one-at-a-time numbers above alternate `recordFraud` with a
`verify` call. A separate test measures pure recording throughput when
clearing a backlog — **100 real `recordFraud` transactions sent in a
tight loop**, no verification interleaved
(`blockchain/scripts/blockchain_throughput_test.py`):

| Metric | Value |
|---|---|
| Transactions | 100 |
| Total wall-clock time | 2.107 s |
| **Throughput** | **47.45 tx/sec** |
| Per-tx mean | 21.07 ms |
| Per-tx std dev | 2.88 ms |
| Per-tx min / max | 18.1 ms / 32.91 ms |

Consistent with the alternating-mode numbers above (~24ms/tx there vs.
~21ms/tx here) — recording throughput doesn't measurably improve or
degrade under a sustained burst on this local chain, i.e. there's no
observed queuing/contention effect at this volume. Raw output:
`ml/models/blockchain_throughput_results.json`.

## Discussion

23.8ms per recorded fraud prediction (on a local chain with 1-block
confirmation) is fast enough that the adaptive blockchain decision
(`mathematical_formulation.md` section 5) — which already limits
recording to HIGH-risk and uncertain MEDIUM-risk predictions rather than
every reading — is a throughput optimization on top of an operation
that was already cheap in absolute terms. The real reason to be
selective about what gets recorded is on-chain storage growth and (on a
real, non-local network) gas cost, not latency.

## Important caveat

**These numbers are from a local Hardhat development chain**, which has
effectively instant block times and no real network latency, gas
market, or consensus delay. A public/testnet deployment (e.g. Sepolia)
would show substantially higher and more variable latency — typically
seconds, not milliseconds, per confirmed transaction — because of real
block times and network propagation. This is explicitly one of the
limitations already listed in the About page and Chapter on Limitations:
this prototype uses a local chain "for academic demonstration," and
these performance numbers should be read in that context, not as a
production SLA.

## What still needs doing

- No testnet/public-network measurement, per the caveat above (local
  Hardhat chain only — no real block time, gas market, or network
  latency was involved in any measurement in this document).
