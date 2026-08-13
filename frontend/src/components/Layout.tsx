import { useQuery } from "@tanstack/react-query";
import { NavLink, Outlet } from "react-router-dom";

import { getHealth } from "@/api/health";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/analyze", label: "Analyze" },
  { to: "/applications", label: "Applications" },
];

export function Layout() {
  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: getHealth,
    // The API may not be running yet in dev, or the model may not be
    // trained -- retry quietly rather than spamming the console.
    retry: 1,
    refetchInterval: 60_000,
  });

  return (
    <div className="app-shell">
      <aside
        style={{
          width: 220,
          borderRight: "1px solid var(--color-border)",
          background: "var(--color-surface)",
          padding: "24px 16px",
          flexShrink: 0,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "0 8px 24px" }}>
          <div
            style={{
              width: 28,
              height: 28,
              borderRadius: 8,
              background: "var(--color-primary)",
              color: "white",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontWeight: 700,
              fontSize: 14,
            }}
          >
            C
          </div>
          <strong style={{ fontSize: 15 }}>CareerMatch AI</strong>
        </div>

        <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              style={({ isActive }) => ({
                padding: "9px 12px",
                borderRadius: 8,
                fontSize: 14,
                fontWeight: 500,
                color: isActive ? "var(--color-primary-dark)" : "var(--color-text)",
                background: isActive ? "var(--color-primary-bg)" : "transparent",
                textDecoration: "none",
              })}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        {health && !health.model_available && (
          <div className="banner banner-warning" style={{ marginTop: 24, fontSize: 12.5 }}>
            Prediction model not trained yet. Run <code>make train</code> on the
            backend to enable category prediction and matching.
          </div>
        )}
      </aside>

      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
