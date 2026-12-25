import { useEffect, useState } from "react";
import { api } from "../services/api.js";
import { Loading, ErrorBanner, EmptyState } from "../components/AsyncState.jsx";
import { ChainStatusBadge, VerificationBadge } from "../components/Badges.jsx";

function truncateHash(hash) {
  if (!hash) return "—";
  return `${hash.slice(0, 10)}…${hash.slice(-8)}`;
}

export default function BlockchainRecords() {
  const [records, setRecords] = useState([]);
  const [chainStatus, setChainStatus] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    api.getBlockchainStatus().then(setChainStatus).catch(() => {});
    api.listBlockchainRecords().then(setRecords).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Blockchain Records</h1>
          <p className="page-subtitle">Fraud record fingerprints registered on the Ethereum-compatible registry</p>
        </div>
      </div>

      {chainStatus && !chainStatus.available && (
        <div className="panel panel-pad mb-16" style={{ borderColor: "var(--accent-amber)", color: "var(--accent-amber)", fontSize: 13 }}>
          <strong>Graceful Degradation Mode:</strong> {chainStatus.message}
        </div>
      )}

      <ErrorBanner message={error} />

      <div className="panel">
        {loading ? (
          <Loading />
        ) : records.length === 0 ? (
          <EmptyState message="No fraud records have been recorded on-chain yet. Use Fraud Detection → Record on Blockchain." />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Meter</th><th>Data Hash</th><th>Transaction Hash</th><th>Block</th><th>Status</th><th>Verification</th></tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <tr key={r.id} onClick={() => setSelected(r)} style={{ cursor: "pointer" }}>
                    <td className="mono-cell">{r.meter_id}</td>
                    <td className="hash-trunc" title={r.data_hash}>{truncateHash(r.data_hash)}</td>
                    <td className="hash-trunc" title={r.transaction_hash}>{truncateHash(r.transaction_hash)}</td>
                    <td className="mono-cell">{r.block_number ?? "—"}</td>
                    <td><ChainStatusBadge status={r.blockchain_status} /></td>
                    <td><VerificationBadge status={r.verification_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selected && (
        <div className="panel panel-pad mt-16">
          <div className="panel-title">
            Record #{selected.id}
            <button className="btn" onClick={() => setSelected(null)} style={{ padding: "4px 10px" }}>Close</button>
          </div>
          <div className="flex-col gap-8" style={{ fontSize: 13 }}>
            <Row label="Meter ID" value={selected.meter_id} />
            <Row label="Fraud Prediction ID" value={`#${selected.fraud_prediction_id}`} />
            <Row label="Data Hash" value={selected.data_hash} mono breakAll />
            <Row label="Transaction Hash" value={selected.transaction_hash} mono breakAll />
            <Row label="Block Number" value={selected.block_number} mono />
            <Row label="Blockchain Status" value={<ChainStatusBadge status={selected.blockchain_status} />} />
            <Row label="Verification Status" value={<VerificationBadge status={selected.verification_status} />} />
          </div>
        </div>
      )}
    </div>
  );
}

function Row({ label, value, mono, breakAll }) {
  return (
    <div className="flex justify-between" style={{ borderBottom: "1px solid var(--border-soft)", padding: "8px 0" }}>
      <span className="text-dim">{label}</span>
      <span className={mono ? "mono-cell" : ""} style={{ textAlign: "right", wordBreak: breakAll ? "break-all" : "normal", maxWidth: "70%" }}>{value ?? "—"}</span>
    </div>
  );
}
