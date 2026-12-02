import { useEffect, useState } from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { api } from "../services/api.js";
import { Loading, ErrorBanner, EmptyState } from "../components/AsyncState.jsx";
import { RiskBadge } from "../components/Badges.jsx";
import { Link } from "react-router-dom";

const RISK_COLORS = { LOW: "#2fd4c4", MEDIUM: "#f5a623", HIGH: "#ef4444" };

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [meters, setMeters] = useState([]);
  const [highRisk, setHighRisk] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getDashboardStats(), api.listMeters(), api.getHighRisk()])
      .then(([s, m, hr]) => {
        setStats(s);
        setMeters(m);
        setHighRisk(hr);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loading label="Pulling live grid statistics…" />;

  const riskCounts = { LOW: 0, MEDIUM: 0, HIGH: 0, UNSCORED: 0 };
  meters.forEach((m) => {
    if (m.risk_level && riskCounts[m.risk_level] !== undefined) riskCounts[m.risk_level] += 1;
    else riskCounts.UNSCORED += 1;
  });
  const riskPieData = [
    { name: "Low", value: riskCounts.LOW, color: RISK_COLORS.LOW },
    { name: "Medium", value: riskCounts.MEDIUM, color: RISK_COLORS.MEDIUM },
    { name: "High", value: riskCounts.HIGH, color: RISK_COLORS.HIGH },
  ].filter((d) => d.value > 0);

  const consumptionBar = meters
    .filter((m) => m.latest_consumption != null)
    .slice(0, 12)
    .map((m) => ({ meter: m.meter_id, kwh: Number(m.latest_consumption.toFixed(2)) }));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Grid Overview</h1>
          <p className="page-subtitle">Live status across all registered smart meters</p>
        </div>
      </div>

      <ErrorBanner message={error} />

      {stats && (
        <div className="stat-grid">
          <StatCard label="Total Meters" value={stats.total_meters} />
          <StatCard label="Total Readings" value={stats.total_readings} />
          <StatCard label="Normal Readings" value={stats.normal_readings} accent="teal" />
          <StatCard label="Suspicious Readings" value={stats.suspicious_readings} accent="red" />
          <StatCard label="High-Risk Meters" value={stats.high_risk_meters} accent="red" />
          <StatCard label="Blockchain Records" value={stats.blockchain_records} />
          <StatCard label="Verified Records" value={stats.verified_records} accent="teal" />
          <StatCard label="Tampered Records" value={stats.tampered_records} accent="red" />
        </div>
      )}

      <div className="chart-grid">
        <div className="panel panel-pad">
          <div className="panel-title">Latest Consumption by Meter (kWh)</div>
          {consumptionBar.length === 0 ? (
            <EmptyState message="No readings yet." />
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={consumptionBar}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1a2439" vertical={false} />
                <XAxis dataKey="meter" tick={{ fill: "#8b97ae", fontSize: 11 }} axisLine={{ stroke: "#223049" }} tickLine={false} />
                <YAxis tick={{ fill: "#8b97ae", fontSize: 11 }} axisLine={{ stroke: "#223049" }} tickLine={false} />
                <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #223049", borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="kwh" fill="#5b8def" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="panel panel-pad">
          <div className="panel-title">Risk Distribution</div>
          {riskPieData.length === 0 ? (
            <EmptyState message="No scored meters yet." />
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={riskPieData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                  {riskPieData.map((entry, i) => <Cell key={i} fill={entry.color} stroke="none" />)}
                </Pie>
                <Legend wrapperStyle={{ fontSize: 12, color: "#8b97ae" }} />
                <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #223049", borderRadius: 8, fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="panel panel-pad">
        <div className="panel-title">Top High-Risk Meters</div>
        {highRisk.length === 0 ? (
          <EmptyState message="No high-risk fraud predictions recorded yet — run Fraud Detection on a meter to populate this." />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Meter</th><th>Risk</th><th>Prediction</th><th>Probability</th><th>Recorded</th>
                </tr>
              </thead>
              <tbody>
                {highRisk.slice(0, 8).map((r) => (
                  <tr key={r.id}>
                    <td><Link to={`/meters/${r.meter_id}`} className="mono-cell">{r.meter_id}</Link></td>
                    <td><RiskBadge level={r.risk_level} /></td>
                    <td className="mono-cell">{r.prediction}</td>
                    <td className="mono-cell">{(r.fraud_probability * 100).toFixed(1)}%</td>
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

function StatCard({ label, value, accent }) {
  return (
    <div className="stat-card">
      <div className="stat-label">{label}</div>
      <div className={`stat-value${accent ? ` accent-${accent}` : ""}`}>{value ?? "—"}</div>
    </div>
  );
}
