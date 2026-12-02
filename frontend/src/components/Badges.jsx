export function RiskBadge({ level }) {
  if (!level) return <span className="badge badge-unverified">—</span>;
  const cls = level.toLowerCase();
  return (
    <span className={`badge badge-${cls}`}>
      <span className={`led ${cls}`} />
      {level}
    </span>
  );
}

export function PredictionBadge({ prediction }) {
  if (!prediction) return <span className="badge badge-unverified">—</span>;
  const cls = prediction.toLowerCase();
  return <span className={`badge badge-${cls}`}>{prediction}</span>;
}

export function VerificationBadge({ status }) {
  const cls = (status || "unverified").toLowerCase();
  const label = status || "UNVERIFIED";
  return <span className={`badge badge-${cls}`}>{label === "VERIFIED" ? "✓ VERIFIED" : label === "TAMPERED" ? "⚠ TAMPERED" : label}</span>;
}

export function ChainStatusBadge({ status }) {
  const cls = (status || "pending").toLowerCase();
  return <span className={`badge badge-${cls}`}>{status || "PENDING"}</span>;
}
