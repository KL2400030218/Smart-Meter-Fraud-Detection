import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
} from "recharts";
import { api } from "../services/api.js";
import { Loading, ErrorBanner, EmptyState } from "../components/AsyncState.jsx";
import { RiskBadge, PredictionBadge } from "../components/Badges.jsx";

export default function MeterDetail() {
  const { meterId } = useParams();
  const [meter, setMeter] = useState(null);
  const [readings, setReadings] = useState([]);
  const [fraudRecords, setFraudRecords] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.getMeter(meterId),
      api.getReadings(meterId, 50),
      api.listFraudRecords({ meter_id: meterId, limit: 20 }),
    ])
      .then(([m, r, f]) => {
        setMeter(m);
        setReadings(r);
        setFraudRecords(f);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [meterId]);

  if (loading) return <Loading />;
  if (error) return <ErrorBanner message={error} />;
  if (!meter) return <EmptyState message="Meter not found." />;

  const historyChart = [...readings].reverse().map((r) => ({
    time: new Date(r.timestamp).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit" }),
    consumption: Number(r.consumption_kwh),
    voltage: Number(r.voltage),
    current: Number(r.current),
  }));

  const avgVoltage = readings.length ? (readings.reduce((s, r) => s + Number(r.voltage), 0) / readings.length).toFixed(1) : "—";
  const avgConsumption = readings.length ? (readings.reduce((s, r) => s + Number(r.consumption_kwh), 0) / readings.length).toFixed(3) : "—";

  return (
    <div>
      <div className="page-header">
        <div>
          <Link to="/meters" className="text-dim" style={{ fontSize: 12 }}>&larr; All meters</Link>
          <h1 className="page-title" style={{ marginTop: 6 }}>{meter.meter_id}</h1>
          <p className="page-subtitle">{meter.consumer_id} · {meter.location}</p>
        </div>
        <RiskBadge level={meter.risk_level} />
      </div>

      <div className="stat-grid">
        <div className="stat-card"><div className="stat-label">Status</div><div className="stat-value" style={{ fontSize: 16 }}>{meter.status}</div></div>
        <div className="stat-card"><div className="stat-label">Latest Consumption</div><div className="stat-value" style={{ fontSize: 20 }}>{meter.latest_consumption?.toFixed(3) ?? "—"} kWh</div></div>
        <div className="stat-card"><div className="stat-label">Avg Consumption (recent)</div><div className="stat-value" style={{ fontSize: 20 }}>{avgConsumption} kWh</div></div>
        <div className="stat-card"><div className="stat-label">Avg Voltage (recent)</div><div className="stat-value" style={{ fontSize: 20 }}>{avgVoltage} V</div></div>
      </div>

      <div className="panel panel-pad mb-16">
        <div className="panel-title">Consumption History</div>
        {historyChart.length === 0 ? (
          <EmptyState message="No readings recorded for this meter yet." />
        ) : (
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={historyChart}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1a2439" vertical={false} />
              <XAxis dataKey="time" tick={{ fill: "#8b97ae", fontSize: 10 }} axisLine={{ stroke: "#223049" }} tickLine={false} minTickGap={40} />
              <YAxis tick={{ fill: "#8b97ae", fontSize: 11 }} axisLine={{ stroke: "#223049" }} tickLine={false} />
              <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #223049", borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="consumption" stroke="#5b8def" strokeWidth={2} dot={false} name="kWh" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="panel">
        <div className="panel-pad" style={{ paddingBottom: 0 }}>
          <div className="panel-title">Fraud Alerts &amp; Risk History</div>
        </div>
        {fraudRecords.length === 0 ? (
          <EmptyState message="No fraud predictions have been run on this meter yet." />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Date</th><th>Risk</th><th>Prediction</th><th>Probability</th><th>Explanation</th></tr>
              </thead>
              <tbody>
                {fraudRecords.map((f) => (
                  <tr key={f.id}>
                    <td className="text-dim">{new Date(f.created_at).toLocaleString()}</td>
                    <td><RiskBadge level={f.risk_level} /></td>
                    <td><PredictionBadge prediction={f.prediction} /></td>
                    <td className="mono-cell">{(f.fraud_probability * 100).toFixed(1)}%</td>
                    <td style={{ maxWidth: 360, whiteSpace: "normal", color: "var(--text-muted)", fontSize: 12.5 }}>
                      {f.explanation?.factors?.join(" ") || "—"}
                    </td>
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
