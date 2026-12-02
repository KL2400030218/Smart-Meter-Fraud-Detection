import { useEffect, useState } from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
} from "recharts";
import { api } from "../services/api.js";
import { Loading, ErrorBanner } from "../components/AsyncState.jsx";

export default function MLModel() {
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getModelMetrics().then(setMetrics).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, []);

  if (loading) return <Loading label="Reading model metrics…" />;
  if (error) return <ErrorBanner message={error} />;
  if (!metrics) return null;

  const selected = metrics.selected_model;
  const selectedResults = metrics.results[selected];
  const cm = selectedResults.confusion_matrix; // [[TN, FP], [FN, TP]]

  const comparisonData = Object.entries(metrics.results).map(([name, r]) => ({
    name: name.replace(" Regression", " Reg.").replace(" Forest", " For."),
    precision: Number((r.precision * 100).toFixed(1)),
    recall: Number((r.recall * 100).toFixed(1)),
    f1: Number((r.f1 * 100).toFixed(1)),
  }));

  const featureImportance = metrics.feature_importance_random_forest
    ? Object.entries(metrics.feature_importance_random_forest)
        .sort((a, b) => b[1] - a[1])
        .map(([name, value]) => ({ name, value: Number((value * 100).toFixed(2)) }))
    : [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">ML Model</h1>
          <p className="page-subtitle">Trained model version {metrics.model_version} — selected: {selected}</p>
        </div>
      </div>

      <div className="stat-grid">
        <StatCard label="Training Samples" value={metrics.training_samples} />
        <StatCard label="Test Samples" value={metrics.test_samples} />
        <StatCard label="Accuracy" value={`${(selectedResults.accuracy * 100).toFixed(2)}%`} accent="teal" />
        <StatCard label="Precision" value={`${(selectedResults.precision * 100).toFixed(2)}%`} />
        <StatCard label="Recall" value={`${(selectedResults.recall * 100).toFixed(2)}%`} />
        <StatCard label="F1-Score" value={`${(selectedResults.f1 * 100).toFixed(2)}%`} accent="teal" />
        <StatCard label="ROC-AUC" value={selectedResults.roc_auc.toFixed(4)} />
        <StatCard label="Fraud / Normal" value={`${metrics.class_balance.fraud} / ${metrics.class_balance.normal}`} />
      </div>

      <div className="chart-grid">
        <div className="panel panel-pad">
          <div className="panel-title">Model Comparison</div>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={comparisonData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1a2439" vertical={false} />
              <XAxis dataKey="name" tick={{ fill: "#8b97ae", fontSize: 11 }} axisLine={{ stroke: "#223049" }} tickLine={false} />
              <YAxis tick={{ fill: "#8b97ae", fontSize: 11 }} axisLine={{ stroke: "#223049" }} tickLine={false} unit="%" />
              <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #223049", borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="precision" fill="#5b8def" radius={[3, 3, 0, 0]} name="Precision" />
              <Bar dataKey="recall" fill="#2fd4c4" radius={[3, 3, 0, 0]} name="Recall" />
              <Bar dataKey="f1" fill="#f5a623" radius={[3, 3, 0, 0]} name="F1" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="panel panel-pad">
          <div className="panel-title">Confusion Matrix — {selected}</div>
          <ConfusionMatrix cm={cm} />
        </div>
      </div>

      {featureImportance.length > 0 && (
        <div className="panel panel-pad">
          <div className="panel-title">Feature Importance (Random Forest)</div>
          <ResponsiveContainer width="100%" height={Math.max(220, featureImportance.length * 28)}>
            <BarChart data={featureImportance} layout="vertical" margin={{ left: 40 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1a2439" horizontal={false} />
              <XAxis type="number" tick={{ fill: "#8b97ae", fontSize: 11 }} axisLine={{ stroke: "#223049" }} tickLine={false} unit="%" />
              <YAxis type="category" dataKey="name" tick={{ fill: "#8b97ae", fontSize: 11 }} axisLine={{ stroke: "#223049" }} tickLine={false} width={170} />
              <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #223049", borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="value" fill="#5b8def" radius={[0, 3, 3, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, accent }) {
  return (
    <div className="stat-card">
      <div className="stat-label">{label}</div>
      <div className={`stat-value${accent ? ` accent-${accent}` : ""}`} style={{ fontSize: 20 }}>{value}</div>
    </div>
  );
}

function ConfusionMatrix({ cm }) {
  if (!cm) return null;
  const [[tn, fp], [fn, tp]] = cm;
  const cellStyle = (bg) => ({
    background: bg, borderRadius: 8, padding: "18px 10px", textAlign: "center",
  });
  return (
    <div style={{ display: "grid", gridTemplateColumns: "auto 1fr 1fr", gap: 8, fontSize: 12 }}>
      <div />
      <div className="text-dim" style={{ textAlign: "center" }}>Predicted Normal</div>
      <div className="text-dim" style={{ textAlign: "center" }}>Predicted Suspicious</div>

      <div className="text-dim" style={{ display: "flex", alignItems: "center" }}>Actual Normal</div>
      <div style={cellStyle("rgba(47,212,196,0.12)")}><div style={{ fontSize: 20, fontFamily: "var(--font-mono)" }}>{tn}</div><div className="text-dim">True Negative</div></div>
      <div style={cellStyle("rgba(239,68,68,0.1)")}><div style={{ fontSize: 20, fontFamily: "var(--font-mono)" }}>{fp}</div><div className="text-dim">False Positive</div></div>

      <div className="text-dim" style={{ display: "flex", alignItems: "center" }}>Actual Suspicious</div>
      <div style={cellStyle("rgba(239,68,68,0.1)")}><div style={{ fontSize: 20, fontFamily: "var(--font-mono)" }}>{fn}</div><div className="text-dim">False Negative</div></div>
      <div style={cellStyle("rgba(47,212,196,0.12)")}><div style={{ fontSize: 20, fontFamily: "var(--font-mono)" }}>{tp}</div><div className="text-dim">True Positive</div></div>
    </div>
  );
}
