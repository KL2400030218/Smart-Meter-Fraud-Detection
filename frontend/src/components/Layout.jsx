import { NavLink, Outlet } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: "grid" },
  { to: "/meters", label: "Smart Meters", icon: "meter" },
  { to: "/fraud-detection", label: "Fraud Detection", icon: "scan" },
  { to: "/fraud-records", label: "Fraud Records", icon: "list" },
  { to: "/blockchain", label: "Blockchain Records", icon: "chain" },
  { to: "/verification", label: "Verification", icon: "check" },
  { to: "/model", label: "ML Model", icon: "cpu" },
  { to: "/about", label: "About", icon: "info" },
];

function Icon({ name }) {
  const common = { className: "nav-icon", viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.8 };
  switch (name) {
    case "grid": return <svg {...common}><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>;
    case "meter": return <svg {...common}><circle cx="12" cy="13" r="8"/><path d="M12 13l3-3M9 6h6"/></svg>;
    case "scan": return <svg {...common}><path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2"/><path d="M7 12h10"/></svg>;
    case "list": return <svg {...common}><path d="M8 6h13M8 12h13M8 18h13"/><path d="M3 6h.01M3 12h.01M3 18h.01"/></svg>;
    case "chain": return <svg {...common}><rect x="2" y="9" width="6" height="6" rx="1"/><rect x="16" y="9" width="6" height="6" rx="1"/><path d="M8 12h8"/></svg>;
    case "check": return <svg {...common}><circle cx="12" cy="12" r="9"/><path d="M8.5 12.5l2.5 2.5 5-5"/></svg>;
    case "cpu": return <svg {...common}><rect x="6" y="6" width="12" height="12" rx="1.5"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/></svg>;
    case "info": return <svg {...common}><circle cx="12" cy="12" r="9"/><path d="M12 8h.01M11 12h1v5h1"/></svg>;
    default: return null;
  }
}

export default function Layout() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">GW</div>
          <div>
            <div className="brand-name">GridWatch</div>
            <div className="brand-sub">Fraud Registry</div>
          </div>
        </div>

        <nav className="nav-group">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <Icon name={item.icon} />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          Academic prototype — synthetic meter
          data, local blockchain demo network.
        </div>
      </aside>

      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
