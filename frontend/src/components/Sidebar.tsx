import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useCurrentUser, useLogout } from "../hooks/useAuthQuery";
import { Icon, IconName } from "./Icon";
import { Wordmark } from "./Wordmark";

interface NavItem {
  to: string;
  label: string;
  icon: IconName;
}

export const Sidebar: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { data: user } = useCurrentUser();
  const logoutMutation = useLogout();
  const [isCollapsed, setIsCollapsed] = useState(false);

  const isActive = (path: string) => location.pathname === path;

  const navItems: NavItem[] = [
    { to: "/dashboard", label: "Dashboard", icon: "dashboard" },
    { to: "/leads", label: "Leads", icon: "leads" },
    { to: "/analytics", label: "Analytics", icon: "analytics" },
    { to: "/ai-tools", label: "AI Tools", icon: "ai" },
    { to: "/campaigns", label: "Campaigns", icon: "campaigns" },
    { to: "/scrapers", label: "Scrapers", icon: "scrapers" },
    { to: "/team", label: "Team", icon: "team" },
    { to: "/settings", label: "Settings", icon: "settings" },
  ];

  const linkClass = (path: string) =>
    // overflow-hidden + nowrap: the label mounts at full width while the rail
    // is still animating from 80px, so without clipping it wraps on top of the
    // icon for the length of the transition.
    `group relative flex items-center gap-3 overflow-hidden whitespace-nowrap rounded-lg px-3 py-2.5 text-sm transition-all ${
      isCollapsed ? "justify-center" : ""
    } ${
      isActive(path)
        ? "bg-white/[0.06] text-white"
        : "text-white/55 hover:bg-white/[0.04] hover:text-white/90"
    }`;

  const handleLogout = () => {
    logoutMutation.mutate(undefined, {
      onSuccess: () => navigate("/login"),
    });
  };

  return (
    <aside
      className={`flex h-full shrink-0 flex-col overflow-hidden bg-chrome text-white shadow-chrome transition-[width] duration-300 ${
        isCollapsed ? "w-20" : "w-64"
      }`}
    >
      {/* Identity. Collapsed, the mark and the toggle stack: side by side they
          don't fit 80px, and the toggle used to be absolutely positioned on top
          of the mark. */}
      <div
        className={`flex border-b border-chrome-line/60 ${
          isCollapsed
            ? "flex-col items-center gap-2 px-2 py-4"
            : "items-center gap-2 px-5 py-5"
        }`}
      >
        {isCollapsed ? (
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-signal text-white">
            <Icon name="signal" size={18} strokeWidth={2} />
          </span>
        ) : (
          <Wordmark size="sm" className="min-w-0 flex-1" />
        )}
        <button
          onClick={() => setIsCollapsed((prev) => !prev)}
          type="button"
          className="shrink-0 rounded-md p-1.5 text-white/50 transition hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal/60"
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-expanded={!isCollapsed}
        >
          <Icon name={isCollapsed ? "chevron-right" : "chevron-left"} size={16} />
        </button>
      </div>

      <p
        className={`px-5 pb-2 pt-5 font-mono text-[10px] uppercase tracking-widest text-white/30 ${
          isCollapsed ? "hidden" : ""
        }`}
      >
        Workspace
      </p>

      <nav className={`flex-1 space-y-1 overflow-y-auto px-3 ${isCollapsed ? "pt-4" : "pt-2"}`}>
        {navItems.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            className={linkClass(item.to)}
            title={isCollapsed ? item.label : undefined}
          >
            {isActive(item.to) && (
              <span className="absolute left-0 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-r-full bg-signal" />
            )}
            <Icon
              name={item.icon}
              size={19}
              className={`shrink-0 ${
                isActive(item.to)
                  ? "text-signal"
                  : "text-current transition-colors"
              }`}
            />
            {!isCollapsed && <span className="font-medium">{item.label}</span>}
          </Link>
        ))}
      </nav>

      {user && (
        <div
          className={`mt-auto border-t border-chrome-line/60 py-4 ${
            isCollapsed ? "px-2" : "px-4"
          }`}
        >
          <div
            className={`flex items-center gap-3 ${
              isCollapsed ? "justify-center" : ""
            }`}
          >
            <div
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-signal/15 font-display text-sm font-semibold text-signal-soft ring-1 ring-signal/25"
              title={isCollapsed ? user.name : undefined}
            >
              {user.name?.charAt(0)?.toUpperCase() || "U"}
            </div>
            {!isCollapsed && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-white">
                  {user.name}
                </p>
                <button
                  onClick={handleLogout}
                  className="font-mono text-[11px] uppercase tracking-wider text-white/45 transition hover:text-signal-soft disabled:opacity-40"
                  disabled={logoutMutation.isPending}
                >
                  {logoutMutation.isPending ? "Signing out…" : "Sign out"}
                </button>
              </div>
            )}
          </div>
          {isCollapsed && (
            <button
              onClick={handleLogout}
              className="mt-3 flex w-full justify-center rounded-md py-1.5 text-white/50 transition hover:bg-white/10 hover:text-signal-soft disabled:opacity-40"
              disabled={logoutMutation.isPending}
              title="Sign out"
            >
              <Icon name="logout" size={16} />
            </button>
          )}
        </div>
      )}
    </aside>
  );
};
