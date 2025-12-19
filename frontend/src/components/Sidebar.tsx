import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useCurrentUser, useLogout } from "../hooks/useAuthQuery";

interface NavItem {
  to: string;
  label: string;
  icon: string;
}

export const Sidebar: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { data: user } = useCurrentUser();
  const logoutMutation = useLogout();
  const [isCollapsed, setIsCollapsed] = useState(false);

  const isActive = (path: string) => location.pathname === path;

  const navItems: NavItem[] = [
    { to: "/dashboard", label: "Dashboard", icon: "📊" },
    { to: "/leads", label: "Leads", icon: "👥" },
    { to: "/analytics", label: "Analytics", icon: "📈" },
    { to: "/ai-tools", label: "AI Tools", icon: "🤖" },
    { to: "/campaigns", label: "Campaigns", icon: "📧" },
    { to: "/scrapers", label: "Scrapers", icon: "🕷️" },
    { to: "/team", label: "Team", icon: "👨‍👩‍👧‍👦" },
    { to: "/settings", label: "Settings", icon: "⚙️" },
  ];

  const linkClass = (path: string) =>
    `flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${
      isCollapsed ? "justify-center" : ""
    } ${
      isActive(path)
        ? "bg-gradient-to-r from-accent to-brand text-white shadow-soft"
        : "text-ink/70 hover:bg-brand-softer/60 hover:text-ink"
    }`;

  const handleLogout = () => {
    logoutMutation.mutate(undefined, {
      onSuccess: () => {
        navigate("/login");
      },
    });
  };

  return (
    <aside
      className={`flex flex-col bg-surface shadow-card min-h-screen border-r border-brand/15 transition-all duration-300 ${
        isCollapsed ? "w-20" : "w-64"
      }`}
    >
      <div
        className={`flex items-center ${isCollapsed ? "px-2" : "px-4"} py-5`}
      >
        <div className="flex-1">
          {isCollapsed ? (
            <span className="text-xl font-semibold text-accent">CA</span>
          ) : (
            <span className="text-xl font-semibold text-ink">
              Client Acquisition
            </span>
          )}
        </div>
        <button
          onClick={() => setIsCollapsed((prev) => !prev)}
          type="button"
          className="p-2 rounded-xl bg-brand-softer/60 text-ink/70 hover:text-ink hover:bg-brand-softer transition"
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? ">" : "<"}
        </button>
      </div>

      <nav className="flex-1 space-y-2 px-2">
        {navItems.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            className={linkClass(item.to)}
            title={isCollapsed ? item.label : undefined}
          >
            <span className="text-lg" aria-hidden="true">
              {item.icon}
            </span>
            {!isCollapsed && <span className="font-medium">{item.label}</span>}
          </Link>
        ))}
      </nav>

      {user && (
        <div
          className={`mt-auto border-t border-brand/15 ${
            isCollapsed ? "px-2" : "px-4"
          } py-5`}
        >
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-full bg-brand-softer/70 flex items-center justify-center text-ink font-semibold">
              {user.name?.charAt(0) || "U"}
            </div>
            {!isCollapsed && (
              <div className="flex-1">
                <p className="text-sm font-semibold text-ink">{user.name}</p>
                <button
                  onClick={handleLogout}
                  className="text-xs text-accent hover:text-ink transition disabled:opacity-40"
                  disabled={logoutMutation.isPending}
                >
                  {logoutMutation.isPending ? "Logging out..." : "Logout"}
                </button>
              </div>
            )}
          </div>
          {isCollapsed && (
            <button
              onClick={handleLogout}
              className="mt-3 w-full text-xs text-accent hover:text-ink transition disabled:opacity-40"
              disabled={logoutMutation.isPending}
              title="Logout"
            >
              Logout
            </button>
          )}
        </div>
      )}
    </aside>
  );
};
