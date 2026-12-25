import { useEffect, useState } from "react";
import { api } from "../services/api.js";
import { ErrorBanner, EmptyState } from "../components/AsyncState.jsx";
import { VerificationBadge } from "../components/Badges.jsx";

export default function Verification() {
  const [records, setRecords] = useState([]);
  const [chainStatus, setChainStatus] = useState(null);
  const [selectedFraudId, setSelectedFraudId] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [verifying, setVerifying] = useState(false);
  const [tampering, setTampering] = useState(false);
  const [tamperedNote, setTamperedNote] = useState(false);

  function loadRecords() {
    api.getBlockchainStatus().then(setChainStatus).catch(() => {});
    api.listBlockchainRecords().then(setRecords).catch((e) => setError(e.message));
  }

  useEffect(loadRecords, []);

  async function handleVerify() {
    if (!selectedFraudId) return;
    setError(null);
    setVerifying(true);
    try {
      const res = await api.verifyRecord(selectedFraudId);
      setResult(res);
      loadRecords();
    } catch (err) {
      setError(err.message);
    } finally {
      setVerifying(false);
    }
  }

  async function handleSimulateTampering() {
    if (!selectedFraudId) return;
    setError(null);
    setTampering(true);
    try {
      // Development-only: directly mutate the DB record to a different
      // risk profile, WITHOUT touching the blockchain, so the next
      // verification produces a genuine hash mismatch.
      await api.devTamper(selectedFraudId, {
        risk_score: 12,
        risk_level: "LOW",
        prediction: "NORMAL",
        fraud_probability: 0.12,
      });
      setTamperedNote(true);
      setResult(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setTampering(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Verification</h1>
          <p className="page-subtitle">Compare the current database record against its on-chain fingerprint</p>
        </div>
      </div>

      <ErrorBanner message={error} />

      {chainStatus && !chainStatus.available && (
        <div className="panel panel-pad mb-16" style={{ borderColor: "var(--accent-amber)", color: "var(--accent-amber)", fontSize: 13 }}>
          <strong>Graceful Degradation Mode:</strong> {chainStatus.message}
        </div>
      )}

      <div className="panel panel-pad mb-16">
        <div className="field">
          <label>Select a fraud record recorded on-chain</label>
          <select value={selectedFraudId} onChange={(e) => { setSelectedFraudId(e.target.value); setResult(null); setTamperedNote(false); }}>
            <option value="">— choose a record —</option>
            {records.map((r) => (
              <option key={r.id} value={r.fraud_prediction_id}>
                #{r.fraud_prediction_id} — {r.meter_id} — block {r.block_number}
              </option>
            ))}
          </select>
        </div>

        <div className="flex gap-12">
          <button className="btn btn-primary" onClick={handleVerify} disabled={!selectedFraudId || verifying}>
            {verifying ? "Verifying…" : "Verify Integrity"}
          </button>
          <button className="btn btn-outline-red" onClick={handleSimulateTampering} disabled={!selectedFraudId || tampering}>
            {tampering ? "Tampering…" : "Simulate Tampering (dev only)"}
          </button>
        </div>

        {tamperedNote && (
          <div className="mt-16" style={{ fontSize: 12.5, color: "var(--accent-amber)" }}>
            The database record was just modified directly (development-only action). Click "Verify Integrity" again to see the mismatch.
          </div>
        )}
      </div>

      {records.length === 0 && <EmptyState message="No records have been recorded on-chain yet." />}

      {result && (
        <div className="panel panel-pad">
          <div className="panel-title">
            Result <VerificationBadge status={result.verification_status} />
          </div>
          <Row label="Database Hash (current)" value={result.database_hash} />
          <Row label="Blockchain Hash (original)" value={result.blockchain_hash} />
          <div style={{ marginTop: 14, fontSize: 12.5, color: "var(--text-muted)" }}>
            {result.verification_status === "VERIFIED"
              ? "The current database record matches exactly what was fingerprinted on-chain — no tampering detected."
              : "The hashes do not match. The database record has changed since it was recorded on the blockchain."}
          </div>
        </div>
      )}
    </div>
  );
}

function Row({ label, value }) {
  return (
    <div style={{ marginBottom: 12 }}>
      <div className="text-dim" style={{ fontSize: 11, marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.05em" }}>{label}</div>
      <div className="mono-cell" style={{ wordBreak: "break-all", fontSize: 13 }}>{value}</div>
    </div>
  );
}
