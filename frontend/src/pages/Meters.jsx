import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api.js";
import { Loading, ErrorBanner, EmptyState } from "../components/AsyncState.jsx";
import { RiskBadge } from "../components/Badges.jsx";

export default function Meters() {
  const [meters, setMeters] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");

  useEffect(() => {
    api.listMeters().then(setMeters).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, []);

  const filtered = meters.filter((m) =>
    !query || m.meter_id.toLowerCase().includes(query.toLowerCase()) ||
    m.location.toLowerCase().includes(query.toLowerCase()) ||
    m.consumer_id.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Smart Meters</h1>
          <p className="page-subtitle">{meters.length} registered meters across the network</p>
        </div>
      </div>

      <ErrorBanner message={error} />

      <div className="filter-bar">
        <input
          placeholder="Search meter ID, consumer ID, or location…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          style={{ minWidth: 280 }}
        />
      </div>

      <div className="panel">
        {loading ? (
          <Loading />
        ) : filtered.length === 0 ? (
          <EmptyState message="No meters match your search." />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Meter ID</th><th>Consumer</th><th>Location</th><th>Status</th>
                  <th>Latest Consumption</th><th>Risk Level</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((m) => (
                  <tr key={m.meter_id}>
                    <td>
                      <Link to={`/meters/${m.meter_id}`} className="mono-cell" style={{ color: "var(--accent-blue)" }}>
                        {m.meter_id}
                      </Link>
                    </td>
                    <td className="mono-cell">{m.consumer_id}</td>
                    <td>{m.location}</td>
                    <td><span className="badge badge-normal">{m.status}</span></td>
                    <td className="mono-cell">{m.latest_consumption != null ? `${m.latest_consumption.toFixed(3)} kWh` : "—"}</td>
                    <td><RiskBadge level={m.risk_level} /></td>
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
