export function Loading({ label = "Loading…" }) {
  return <div className="loading-state">{label}</div>;
}

export function ErrorBanner({ message }) {
  if (!message) return null;
  return <div className="error-banner">{message}</div>;
}

export function EmptyState({ message }) {
  return <div className="empty-state">{message}</div>;
}
