import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api.js";
import { Loading, ErrorBanner, EmptyState } from "../components/AsyncState.jsx";
import { RiskBadge, PredictionBadge } from "../components/Badges.jsx";

export default function FraudRecords() {
  const [records, setRecords] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [riskFilter, setRiskFilter] = useState("");
  const [predictionFilter, setPredictionFilter] = useState("");
  const [meterFilter, setMeterFilter] = useState("");

  function load() {
    setLoading(true);
    const params = {};
    if (riskFilter) params.risk_level = riskFilter;
    if (predictionFilter) params.prediction = predictionFilter;
    if (meterFilter) params.meter_id = meterFilter;
    api.listFraudRecords(params).then(setRecords).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }

  useEffect(load, [riskFilter, predictionFilter, meterFilter]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Fraud Records</h1>
          <p className="page-subtitle">All ML predictions run across the network</p>
        </div>
      </div>

      <ErrorBanner message={error} />

      <div className="filter-bar">
        <select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)}>
          <option value="">All risk levels</option>
          <option value="LOW">Low</option>
          <option value="MEDIUM">Medium</option>
          <option value="HIGH">High</option>
        </select>
        <select value={predictionFilter} onChange={(e) => setPredictionFilter(e.target.value)}>
          <option value="">All predictions</option>
          <option value="NORMAL">Normal</option>
          <option value="SUSPICIOUS">Suspicious</option>
        </select>
        <input placeholder="Filter by meter ID…" value={meterFilter} onChange={(e) => setMeterFilter(e.target.value)} />
      </div>

      <div className="panel">
        {loading ? (
          <Loading />
        ) : records.length === 0 ? (
          <EmptyState message="No fraud records match these filters." />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>ID</th><th>Meter</th><th>Risk</th><th>Prediction</th><th>Probability</th><th>Model</th><th>Date</th></tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <tr key={r.id}>
                    <td className="mono-cell">#{r.id}</td>
                    <td><Link to={`/meters/${r.meter_id}`} className="mono-cell" style={{ color: "var(--accent-blue)" }}>{r.meter_id}</Link></td>
                    <td><RiskBadge level={r.risk_level} /></td>
                    <td><PredictionBadge prediction={r.prediction} /></td>
                    <td className="mono-cell">{(r.fraud_probability * 100).toFixed(1)}%</td>
                    <td className="mono-cell">{r.model_version}</td>
                    <td className="text-dim">{new Date(r.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
