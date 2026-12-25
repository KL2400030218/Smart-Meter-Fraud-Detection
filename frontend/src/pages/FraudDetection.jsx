import { useEffect, useState } from "react";
import { api } from "../services/api.js";
import { ErrorBanner } from "../components/AsyncState.jsx";
import { RiskBadge, PredictionBadge } from "../components/Badges.jsx";

const initialForm = {
  meter_id: "",
  timestamp: new Date().toISOString().slice(0, 16),
  consumption_kwh: "",
  voltage: "230",
  current: "",
  power_factor: "0.95",
};

export default function FraudDetection() {
  const [meters, setMeters] = useState([]);
  const [form, setForm] = useState(initialForm);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [recording, setRecording] = useState(false);
  const [chainResult, setChainResult] = useState(null);

  useEffect(() => {
    api.listMeters().then(setMeters).catch(() => {});
  }, []);

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setResult(null);
    setChainResult(null);
    setSubmitting(true);
    try {
      const payload = {
        meter_id: form.meter_id,
        timestamp: new Date(form.timestamp).toISOString(),
        consumption_kwh: parseFloat(form.consumption_kwh),
        voltage: parseFloat(form.voltage),
        current: parseFloat(form.current),
        power_factor: parseFloat(form.power_factor),
      };
      const res = await api.predict(payload);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRecordOnChain() {
    if (!result) return;
    setRecording(true);
    setError(null);
    try {
      const res = await api.recordOnBlockchain(result.fraud_prediction_id);
      setChainResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setRecording(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Fraud Detection</h1>
          <p className="page-subtitle">Analyze a single meter reading against the trained RF + XGBoost + LightGBM soft-voting ensemble</p>
        </div>
      </div>

      <ErrorBanner message={error} />

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        <form onSubmit={handleSubmit} className="panel panel-pad">
          <div className="field">
            <label>Meter ID</label>
            <input
              list="meter-options"
              placeholder="e.g. M1002"
              value={form.meter_id}
              onChange={(e) => update("meter_id", e.target.value)}
              required
            />
            <datalist id="meter-options">
              {meters.map((m) => <option key={m.meter_id} value={m.meter_id} />)}
            </datalist>
          </div>

          <div className="field">
            <label>Timestamp</label>
            <input type="datetime-local" value={form.timestamp} onChange={(e) => update("timestamp", e.target.value)} required />
          </div>

          <div className="field">
            <label>Consumption (kWh)</label>
            <input type="number" step="0.001" placeholder="e.g. 2.1" value={form.consumption_kwh} onChange={(e) => update("consumption_kwh", e.target.value)} required />
          </div>

          <div className="field">
            <label>Voltage (V)</label>
            <input type="number" step="0.1" value={form.voltage} onChange={(e) => update("voltage", e.target.value)} required />
          </div>

          <div className="field">
            <label>Current (A)</label>
            <input type="number" step="0.1" placeholder="e.g. 9.2" value={form.current} onChange={(e) => update("current", e.target.value)} required />
          </div>

          <div className="field">
            <label>Power Factor (0–1)</label>
            <input type="number" step="0.01" min="0" max="1" value={form.power_factor} onChange={(e) => update("power_factor", e.target.value)} required />
          </div>

          <button className="btn btn-primary" type="submit" disabled={submitting} style={{ width: "100%", justifyContent: "center" }}>
            {submitting ? "Analyzing…" : "Analyze Meter"}
          </button>
        </form>

        <div className="panel panel-pad">
          <div className="panel-title">Result</div>
          {!result ? (
            <div className="empty-state" style={{ padding: "60px 10px" }}>
              Submit a reading to see the fraud probability, risk score, and explanation.
            </div>
          ) : (
            <div>
              <div className="flex items-center gap-12 mb-16">
                <RiskBadge level={result.risk_level} />
                <PredictionBadge prediction={result.prediction} />
              </div>

              <div className="stat-grid" style={{ gridTemplateColumns: "1fr 1fr", marginBottom: 18 }}>
                <div className="stat-card">
                  <div className="stat-label">Fraud Probability</div>
                  <div className="stat-value">{(result.fraud_probability * 100).toFixed(1)}%</div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">Risk Score</div>
                  <div className="stat-value">{result.risk_score}/100</div>
                </div>
              </div>

              <div className="mb-16">
                <div className="stat-label mb-16">Why was this meter flagged?</div>
                <ul style={{ margin: 0, paddingLeft: 18, color: "var(--text-muted)", fontSize: 13, lineHeight: 1.7 }}>
                  {result.explanation.factors.map((f, i) => <li key={i}>{f}</li>)}
                </ul>
                <div className="text-dim" style={{ fontSize: 11, marginTop: 8 }}>
                  Explanation type: {result.explanation.type === "rule_based" ? "rule-based (not a direct SHAP/model output)" : result.explanation.type}
                </div>
              </div>

              <div className="mb-16 panel panel-pad" style={{ background: "var(--bg-grid)" }}>
                <div className="stat-label mb-16">Adaptive Blockchain Decision</div>
                <div className="flex items-center gap-8" style={{ marginBottom: 6 }}>
                  <span className={`badge ${result.blockchain_decision.record_on_chain ? "badge-high" : "badge-normal"}`}>
                    {result.blockchain_decision.record_on_chain ? "Recommended: Record" : "Not recommended"}
                  </span>
                  <span className="text-dim mono-cell" style={{ fontSize: 11 }}>
                    entropy={result.blockchain_decision.entropy}
                  </span>
                </div>
                <div className="text-muted" style={{ fontSize: 12.5 }}>{result.blockchain_decision.reason}</div>
              </div>

              <button className="btn btn-primary" onClick={handleRecordOnChain} disabled={recording || !!chainResult}>
                {recording ? "Recording…" : chainResult ? "Recorded on blockchain ✓" : "Record on Blockchain"}
              </button>

              {chainResult && (
                <div className="mt-16 panel panel-pad" style={{ background: "var(--bg-grid)" }}>
                  <div className="stat-label mb-16">Blockchain Status: {chainResult.blockchain_status}</div>
                  <div className="mono-cell" style={{ marginBottom: 6, wordBreak: "break-all" }}>Tx: {chainResult.transaction_hash}</div>
                  <div className="mono-cell" style={{ wordBreak: "break-all" }}>Block: {chainResult.block_number}</div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
